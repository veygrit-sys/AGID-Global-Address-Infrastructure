"""Bounded actual OSM and Overture geometry comparison; no national extrapolation."""
import io,urllib.request,zipfile,tempfile,pathlib,json,hashlib,concurrent.futures
import pyarrow.parquet as pq
import shapely as sh
from shapely.ops import transform
from pyproj import Transformer
import pyogrio
BOX=(9.51,47.13,9.53,47.15)
REGION=sh.box(*BOX)
PROJECT=Transformer.from_crs(4326,32632,always_xy=True).transform
INDEX="https://stac.overturemaps.org/2026-12-16.0/collections.parquet"
OSM="https://download.geofabrik.de/europe/liechtenstein/liechtenstein-latest-free.gpkg.zip"
def fetch(url,limit=50_000_000):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CountryProfileResearch/3.0'}),timeout=45) as r:
  b=r.read(limit+1)
 if len(b)>limit:raise ValueError("download limit")
 return b
class Range(io.RawIOBase):
 def __init__(self,url,size,limit=80_000_000):self.url=url;self.size=size;self.pos=0;self.used=0;self.limit=limit
 def readable(self):return True
 def seekable(self):return True
 def tell(self):return self.pos
 def seek(self,n,whence=0):
  self.pos=n if whence==0 else self.pos+n if whence==1 else self.size+n
  if not 0<=self.pos<=self.size:raise ValueError("bad offset")
  return self.pos
 def read(self,n=-1):
  n=min(self.size-self.pos,n if n>=0 else self.size)
  if not n:return b''
  if self.used+n>self.limit:raise ValueError("range budget exceeded")
  a=self.pos;z=a+n-1
  with urllib.request.urlopen(urllib.request.Request(self.url,headers={'Range':f'bytes={a}-{z}'}),timeout=45) as r:
   if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {a}-{z}/{self.size}':raise ValueError("range not honored")
   b=r.read(n+1)
  if len(b)!=n:raise ValueError("range length")
  self.pos+=n;self.used+=n
  return b
def stats(geoms,road):
 clipped=[g.intersection(REGION) for g in geoms if g is not None and g.intersects(REGION)]
 clipped=[g for g in clipped if not g.is_empty and (g.length>0 if road else g.area>0)]
 amount=sum((transform(PROJECT,g).length/1000 if road else transform(PROJECT,g).area) for g in clipped)
 return {'features_intersecting':len(clipped),'clipped_road_km' if road else 'clipped_building_area_m2':round(amount,3)}
def osm(blob):
 with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(io.BytesIO(blob)) as z:
  files=[i for i in z.infolist() if i.filename.endswith('.gpkg') and i.file_size<50_000_000]
  if len(files)!=1:raise ValueError('archive schema')
  p=pathlib.Path(d)/'sample.gpkg';p.write_bytes(z.read(files[0]))
  out={}
  for name,layer in [('building','gis_osm_buildings_a_free'),('road','gis_osm_roads_free')]:
   meta,t=pyogrio.read_arrow(p,layer=layer,bbox=BOX,columns=['fclass'] if name=='road' else [],return_fids=False)
   geom=meta['geometry_name']
   if name=='road':
    # Motor-road classes only, excludes paths and footways.
    classes={'motorway','trunk','primary','secondary','tertiary','unclassified','residential','service','living_street','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
    t=t.filter(__import__('pyarrow').array([x in classes for x in t['fclass'].to_pylist()]))
   out[name]=stats(sh.from_wkb(t[geom].to_pylist()),name=='road')
  return out
def overlaps(b):
 return b['xmin']<=BOX[2] and b['xmax']>=BOX[0] and b['ymin']<=BOX[3] and b['ymax']>=BOX[1]
def over_file(r):
 asset=r['assets']['aws'];f=Range(asset['href'],asset['file:size']);p=pq.ParquetFile(f)
 paths={p.metadata.row_group(0).column(i).path_in_schema:i for i in range(p.metadata.num_columns)}
 keys=['bbox.xmin','bbox.ymin','bbox.xmax','bbox.ymax']
 if not all(k in paths for k in keys):raise ValueError('bbox schema '+str(list(paths)[:30]))
 groups=[]
 for i in range(p.num_row_groups):
  g=p.metadata.row_group(i);s=[g.column(paths[k]).statistics for k in keys]
  if not all(x is not None and x.has_min_max for x in s) or overlaps(dict(zip(['xmin','ymin','xmax','ymax'],[s[0].min,s[1].min,s[2].max,s[3].max]))):groups.append(i)
 road=r['collection']=='segment'
 geoms=[];motor=[];classes=__import__('collections').Counter()
 for i in groups:
  t=p.read_row_group(i,columns=['bbox','geometry']+(['subtype','class'] if road else []))
  for row in t.to_pylist():
   if overlaps(row['bbox']) and (not road or row['subtype']=='road'):
    g=sh.from_wkb(row['geometry']);geoms.append(g)
    if road and g.intersects(REGION):
     classes[str(row['class'])]+=1
     if row['class'] in {'motorway','trunk','primary','secondary','tertiary','unclassified','residential','service','living_street','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}:motor.append(g)
 return {'collection':r['collection'],'asset':asset['href'],'row_groups':len(groups),'total_row_groups':p.num_row_groups,'bytes':f.used,'stats':stats(geoms,road),**({'motor_road_class_sample':stats(motor,True),'road_classes':dict(classes)} if road else {})}
def run(index,blob):
 rows=[r for r in pq.read_table(io.BytesIO(index)).to_pylist() if r['collection'] in ('building','segment') and overlaps(r['bbox'])]
 if not rows or len(rows)>10:raise ValueError('asset count')
 out={'bbox':BOX,'osm_sha256':hashlib.sha256(blob).hexdigest(),'index_sha256':hashlib.sha256(index).hexdigest(),'osm':osm(blob),'overture':[],'errors':[]}
 with concurrent.futures.ThreadPoolExecutor(2) as ex:
  for f in [ex.submit(over_file,r) for r in rows]:
   try:out['overture'].append(f.result())
   except Exception as e:out['errors'].append(str(e))
 return out
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--index');a.add_argument('--osm');a.add_argument('--out',required=True);args=a.parse_args()
 result=run(pathlib.Path(args.index).read_bytes() if args.index else fetch(INDEX),pathlib.Path(args.osm).read_bytes() if args.osm else fetch(OSM));pathlib.Path(args.out).write_text(json.dumps(result,indent=2));print(json.dumps(result))
