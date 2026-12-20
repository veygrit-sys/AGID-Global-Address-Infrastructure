"""BID-independent supplemental source adapters. Missing remains missing; release-pinned sources.
Usage: python country_profile_deepen.py --snapshot expanded.json --out supplement.json [--cache DIR]
"""
import argparse,collections,concurrent.futures,datetime,hashlib,io,json,math,pathlib,re,unicodedata,urllib.request,urllib.parse,zipfile
SOURCES={
'admin1':'https://download.geonames.org/export/dump/admin1CodesASCII.txt',
'admin2':'https://download.geonames.org/export/dump/admin2Codes.txt',
'cldr':'https://raw.githubusercontent.com/unicode-org/cldr-json/main/cldr-json/cldr-core/supplemental/territoryInfo.json',
'likely':'https://raw.githubusercontent.com/unicode-org/cldr-json/main/cldr-json/cldr-core/supplemental/likelySubtags.json',
'upuxlsx':'https://www.upu.int/getmedia/8be11347-b0a4-455c-a898-f1688ca29e27/2026sPSR2IPDTable.xlsx',
'postalstats':'https://www.upu.int/getmedia/34b2411a-b83c-457e-a8cc-02701a86c4ad/202512postalStatistics2024MainReport_EN_FR',
'native':'https://query.wikidata.org/sparql?query='+urllib.parse.quote('SELECT ?cc ?native WHERE {?item wdt:P297 ?cc; wdt:P1705 ?native.}')+'&format=json',
'postcodes':'https://download.geonames.org/export/zip/allCountries.zip',
'gtmixlsx':'https://datacatalogfiles.worldbank.org/ddh-published/0037889/DR0095721/WBG_GovTech_Dataset_Dec2025.xlsx',
'wbpop':'https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json&per_page=20000',
'wbland':'https://api.worldbank.org/v2/country/all/indicator/AG.LND.TOTL.K2?format=json&per_page=20000',
}
ALIASES={'Korea (Rep.)':'KR','Türkiye':'TR','Moldova (Rep.)':'MD','Iran (Islamic Rep.)':'IR','Russian Federation':'RU','Tanzania (United Rep.)':'TZ',"Côte d'Ivoire":'CI',"Lao People's Dem. Rep.":'LA','Brunei Darussalam':'BN','Venezuela (Bolivarian Rep.)':'VE','Congo':'CG','Dem. Rep. of the Congo':'CD','Central African Rep.':'CF'}
# Separate items and operator-scoped denominators, rather than an ambiguous total.
METRICS={'2.1':'licensed_operators','3.1':'postal_employees','4.1':'permanent_post_offices','4.6':'mobile_post_offices','8.1':'urban_deliveries_per_day','8.2':'rural_deliveries_per_week','8.3':'post_office_boxes','8.4':'post_office_box_items_pct','8.5':'home_delivery_population_pct','8.6':'pickup_population_pct','8.7':'unserved_population_pct','8.8':'priority_mail_standard_days','8.9':'priority_mail_target_pct','8.10':'priority_mail_actual_pct','9.2':'domestic_letter_items','9.3':'outbound_letter_items','9.4':'inbound_letter_items','10.1':'domestic_express_items','10.4':'domestic_parcel_items'}
def fetch(name,cache):
 p=pathlib.Path(cache)/name if cache else None
 if p and p.is_file():return p.read_bytes(),'cached bytes; retrieval timestamp not independently recorded'
 with urllib.request.urlopen(urllib.request.Request(SOURCES[name],headers={'User-Agent':'CountryProfileResearch/3.0'}),timeout=60) as r:b=r.read(30_000_001)
 if len(b)>30_000_000:raise ValueError('source exceeds bound')
 return b,datetime.datetime.now(datetime.timezone.utc).isoformat()
def norm(s):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower())
def pdf_stats(b,codes):
 import fitz
 out={};d=fitz.open(stream=b,filetype='pdf')
 for i,p in enumerate(d):
  words=p.get_text('words')
  head=[w[4] for w in words if 30<w[1]<50 and (w[0]<55 or w[0]>520) and w[4] in codes]
  years={int(w[4]):w[2] for w in words if 50<w[1]<80 and w[4] in ('2020','2021','2022','2023','2024')}
  if len(head)!=1 or len(years)!=5:continue
  cc=head[0]
  for w in words:
   code=w[4]
   if w[0]>50 or code not in METRICS:continue
   for year,right in years.items():
    # Values are right-aligned 62-point columns. Require numeric tokens and reject symbols/ND/NA.
    tokens=sorted((t for t in words if abs(t[1]-w[1])<1.5 and right-59<t[0] and t[2]<right+1 and t[0]<right),key=lambda t:t[0])
    s=''.join(t[4] for t in tokens).replace(',','.')
    if not re.fullmatch(r'\d+(?:\.\d+)?',s):continue
    x=float(s);m=METRICS[code]
    if m.endswith('_pct') and x>100:continue
    k=(cc,year,m)
    if k in out:raise ValueError('duplicate country/year/metric '+str(k))
    out[k]={'value':int(x) if x.is_integer() else x,'pdf_page':i+1,'heading':code}
 return out
def run(snap,raw,meta):
 p=snap['profiles'];result={cc:{} for cc in p};coverage=collections.Counter();series={};unmatched=[]
 def put(cc,k,v,source,year=None,status='observed'):
  if cc in result and v is not None and v!=[]:
   result[cc][k]={'value':v,'source':source,'year':year,'status':status};coverage[k]+=1
 for source in ['admin1','admin2']:
  if source not in raw:continue
  counts=collections.defaultdict(set)
  for line in raw[source].decode().splitlines():
   parts=line.split('\t');code=parts[0];cc=code.split('.')[0]
   if len(parts)==4 and cc in p and len(code.split('.'))==int(source[-1])+1:counts[cc].add(code)
  for cc,vals in counts.items():put(cc,'geonames_'+source+'_listed_count',len(vals),source,status='proxy')
 if 'cldr' in raw and 'likely' in raw:
  c=json.loads(raw['cldr'])['supplemental'];l=json.loads(raw['likely'])['supplemental'];assert c['version']['_cldrVersion']==l['version']['_cldrVersion']
  for cc,v in c['territoryInfo'].items():
   langs=v.get('languagePopulation',{});scripts=set()
   for lang in langs:
    tag=lang.replace('_','-');parts=tag.split('-')
    s=next((x for x in parts[1:] if len(x)==4),None)
    if not s:
     likely=l['likelySubtags'].get(tag+'-'+cc) or l['likelySubtags'].get(tag)
     if likely:s=next((x for x in likely.split('-')[1:] if len(x)==4),None)
    if s:scripts.add(s)
   if scripts:put(cc,'cldr_candidate_scripts',sorted(scripts),'cldr+likely',status='proxy')
   paths={s:('rtl' if s in {'Arab','Hebr','Syrc','Thaa','Nkoo','Adlm','Rohg','Samr','Mand'} else 'unknown') for s in scripts}
   # Do not infer LTR from an incomplete RTL allowlist; known common scripts only.
   for s in scripts & {'Latn','Cyrl','Grek','Hans','Hant','Jpan','Kore','Deva','Beng','Thai','Ethi','Armn','Geor','Taml','Telu','Mlym','Knda','Gujr','Guru','Laoo','Khmr','Mymr'}:paths[s]='ltr-default'
   if paths:put(cc,'cldr_candidate_writing_directions',paths,'cldr+likely',status='proxy')
 hist={}
 for src in ('wbpop','wbland'):
  if src in raw:
   data=json.loads(raw[src]);assert int(data[0]['pages'])==1
   hist[src]={(r['country']['id'],int(r['date'])):r['value'] for r in data[1] if r['value'] is not None}
 if 'native' in raw:
  names=collections.defaultdict(set)
  for r in json.loads(raw['native'])['results']['bindings']:
   names[r['cc']['value']].add((r['native'].get('xml:lang','und'),r['native']['value']))
  for cc,vals in names.items():put(cc,'wikidata_native_names',[{'lang':l,'name':v} for l,v in sorted(vals)],'native',status='proxy')
 if 'postcodes' in raw:
  found=collections.defaultdict(set)
  with zipfile.ZipFile(io.BytesIO(raw['postcodes'])) as z:
   info=z.getinfo('allCountries.txt')
   if info.file_size>200_000_000:raise ValueError('postal archive too large')
   with z.open(info) as f:
    for line in io.TextIOWrapper(f,encoding='utf-8'):
     row=line.rstrip('\n').split('\t')
     if len(row)==12 and row[0] in p and row[1]:found[row[0]].add(row[1])
  for cc,vals in found.items():put(cc,'geonames_listed_distinct_postcodes',len(vals),'postcodes',status='proxy')
 if 'gtmixlsx' in raw:
  import openpyxl
  iso3={v['iso_alpha3']['value']:cc for cc,v in p.items() if 'iso_alpha3' in v}
  w=openpyxl.load_workbook(io.BytesIO(raw['gtmixlsx']),read_only=True,data_only=True)
  rows=iter(w['GTMI_Groups'].iter_rows(max_col=5,values_only=True))
  assert next(rows)==('Year','Code','Economy','Grp','GTMI')
  for year,iso,_,_,x in rows:
   if year==2025 and isinstance(x,(int,float)) and 0<=x<=1:put(iso3.get(iso.strip()),'wb_govtech_maturity_index',x,'gtmixlsx',2025)
  rows=iter(w['External'].iter_rows(max_col=4,values_only=True));next(rows);assert next(rows)==('Code','Country Name','E-Gov Rank','E-Gov Index')
  for iso,_,_,x in rows:
   if isinstance(iso,str) and isinstance(x,(int,float)) and 0<=x<=1:put(iso3.get(iso.strip()),'un_egdi_via_worldbank',x,'gtmixlsx',2024)
  w.close()
 for cc,v in p.items():
  a=v.get('surface_area_km2',{});b=v.get('land_area_km2',{});r=v.get('road_length_km_historical',{})
  if a.get('year') and a.get('year')==b.get('year') and a['value']>=b['value']>=0:put(cc,'water_area_difference_km2',a['value']-b['value'],'snapshot:wdi_surface_land',a['year'],'derived')
  land=hist.get('wbland',{}).get((cc,r.get('year')))
  if r.get('year') and land and land>0:put(cc,'historical_road_density_same_year',r['value']/land,'wbland+snapshot_road',r['year'],'derived')
  h=v.get('un_average_household_size',{});pop=v.get('population',{})
  population=hist.get('wbpop',{}).get((cc,h.get('year')))
  if h.get('year') and population and h['value']>0:put(cc,'household_count_population_div_size',round(population/h['value']),'wbpop+snapshot_household',h['year'],'proxy')
  # No claim of habitable land: built surface is a lower-scope related measurement only.
  if 'ghsl_built_surface_km2' in v:put(cc,'built_surface_habitation_proxy',v['ghsl_built_surface_km2']['value'],'snapshot:ghsl',v['ghsl_built_surface_km2']['year'],'proxy')
 if 'upuxlsx' in raw:
  import openpyxl
  names=collections.defaultdict(set)
  for cc,v in p.items():
   for f in ('country_name','country_name_en'):
    if f in v:names[norm(v[f]['value'])].add(cc)
  w=openpyxl.load_workbook(io.BytesIO(raw['upuxlsx']),read_only=True,data_only=True);rows=iter(w.active.values)
  if next(rows)!=('Country_name','PDL','Reliability','Reach','Relevance','Resilience','2IPD score before bonus','Bonus','2IPD score after bonus'):raise ValueError('UPU schema')
  used=set()
  for r in rows:
   name=r[0]
   if not name:continue
   cc=ALIASES.get(name);matches=names[norm(name)]
   if not cc and len(matches)==1:cc=next(iter(matches))
   if not cc or cc in used or cc not in p:unmatched.append(name);continue
   used.add(cc)
   for key,x in zip(['pdl','reliability','reach','relevance','resilience','before_bonus','bonus','after_bonus'],r[1:]):
    if isinstance(x,(int,float)):put(cc,'upu_2ipd_'+key,x,'upuxlsx',2026)
  w.close()
 if 'postalstats' in raw:
  for (cc,year,key),value in pdf_stats(raw['postalstats'],set(p)).items():
   series.setdefault(cc,{}).setdefault(str(year),{})[key]=value
  for cc,years in series.items():
   for key in METRICS.values():
    for year,values in sorted(years.items(),reverse=True):
     if key in values:
      put(cc,'upu_'+key,values[key]['value'],'postalstats',int(year));break
 return {'schema':'country-profile-supplement-v0.3','profiles':result,'coverage':dict(coverage),'sources':meta,'postal_panel':series,'unmatched_upu_entities':unmatched}
def main():
 a=argparse.ArgumentParser();a.add_argument('--snapshot',required=True);a.add_argument('--out',required=True);a.add_argument('--cache');args=a.parse_args()
 raw={};meta={}
 with concurrent.futures.ThreadPoolExecutor(6) as ex:
  fs={n:ex.submit(fetch,n,args.cache) for n in SOURCES}
  for n,f in fs.items():
   try:
    b,t=f.result();raw[n]=b;meta[n]={'url':SOURCES[n],'sha256':hashlib.sha256(b).hexdigest(),'retrieved':t}
   except Exception as e:meta[n]={'url':SOURCES[n],'error':str(e)}
 r=run(json.load(open(args.snapshot)),raw,meta)
 pathlib.Path(args.out).write_text(json.dumps(r,ensure_ascii=False,sort_keys=True));print(json.dumps({k:v for k,v in r.items() if k not in ('profiles','postal_panel')},ensure_ascii=False))
if __name__=='__main__':main()
