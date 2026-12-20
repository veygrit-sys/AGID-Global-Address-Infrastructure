#!/usr/bin/env python3
"""Country profile v2: bounded bulk open-data adapters, no BID runtime dependency."""
import argparse,csv,gzip,io,json,math,zipfile,urllib.request,urllib.parse,hashlib,datetime,concurrent.futures,collections,pathlib
import country_profile_sync as base
CODES=base.CODES
SOURCES={
 "ourairports":("https://davidmegginson.github.io/ourairports-data/airports.csv","https://ourairports.com/data/","OurAirports public domain, non-closed airport types only; not official inventory"),
 "un_households":("https://www.un.org/development/desa/pd/sites/www.un.org.development.desa.pd/files/undesa_pd_2022_hh-size-composition.xlsx","https://www.un.org/development/desa/pd/data/household-size-and-composition","United Nations DESA Database on Household Size and Composition 2022; CC BY 3.0 IGO"),
 "libaddressinput":("https://raw.githubusercontent.com/google/libaddressinput/master/testdata/countryinfo.txt","https://github.com/google/libaddressinput","Google libaddressinput CC BY 4.0 test fixture; not current official address evidence"),
 "un_wpp":("https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_Demographic_Indicators_Medium.csv.gz","https://population.un.org/wpp/","UN DESA WPP 2024 medium variant"),
 "worldpop":("https://api.worldpop.org/v3/countries?year=2025","https://www.worldpop.org/","WorldPop v3, 2025 model estimate"),
 "natural_earth":("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_admin_0_map_units.geojson","https://www.naturalearthdata.com/about/terms-of-use/","Natural Earth 5.1.2, 1:50m map units"),
 "ghsl":("https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_WUP_COUNTRY_STATS_GLOBE_R2025A/V1-0/GHS_WUP_COUNTRY_STATS_GLOBE_R2025A_V1_0.zip","https://human-settlement.emergency.copernicus.eu/ghs_wup_country_stats_r2025a.php","EC JRC GHS-WUP-COUNTRY-STATS R2025A V1.0; doi:10.2905/ee52f334-aaee-4b9e-aa00-d38ecf6c11a9"),
 "geonames_cities":("https://download.geonames.org/export/dump/cities15000.zip","https://www.geonames.org/export/","GeoNames cities15000 subset; not census"),
 "geofabrik":("https://download.geofabrik.de/index-v1-nogeom.json","https://www.openstreetmap.org/copyright","Geofabrik OSM extract index; not road/building coverage"),
 "iana":("https://data.iana.org/time-zones/tzdb/zone1970.tab","https://www.iana.org/time-zones","IANA tzdb zone1970.tab"),
 "wikidata":("https://query.wikidata.org/sparql?query="+urllib.parse.quote('SELECT ?cc ?item ?itemLabel ?officialLabel WHERE {?item wdt:P297 ?cc. OPTIONAL {?item wdt:P37 ?official.} SERVICE wikibase:label {bd:serviceParam wikibase:language "en".}}')+"&format=json","https://www.wikidata.org/wiki/Wikidata:Licensing","Wikidata CC0 candidate statements; not certified official language"),
 "overture":("https://stac.overturemaps.org/catalog.json","https://docs.overturemaps.org/","Overture STAC release catalog only"),
 "upu":("https://www.upu.int/en/Universal-Postal-Union/Activities/Research-Publications/Postal-Statistics","https://www.upu.int/en/Universal-Postal-Union/Activities/Research-Publications/Postal-Statistics","UPU postal statistics discovery only"),
}
EXTRA_WB={
 "rail_lines_km":"IS.RRS.TOTL.KM","road_length_km_historical":"IS.ROD.TOTL.KM",
 "port_container_traffic_teu":"IS.SHP.GOOD.TU","air_carrier_departures":"IS.AIR.DPRT",
 "lpi_overall":"LP.LPI.OVRL.XQ","trade_exports_current_usd":"NE.EXP.GNFS.CD",
 "trade_imports_current_usd":"NE.IMP.GNFS.CD","fixed_broadband_per_100":"IT.NET.BBND.P2",
 "agricultural_land_pct":"AG.LND.AGRI.ZS","arable_land_pct":"AG.LND.ARBL.ZS",
 "renewable_electricity_pct":"EG.ELC.RNEW.ZS","urban_population_count":"SP.URB.TOTL",
 "rural_population_count":"SP.RUR.TOTL","literacy_adult_pct":"SE.ADT.LITR.ZS",
 "gdp_growth_pct":"NY.GDP.MKTP.KD.ZG","merchandise_trade_pct_gdp":"TG.VAL.TOTL.GD.ZS",
}
def get(url):
 q=urllib.request.Request(url,headers={"User-Agent":"CountryProfileResearch/2.0 (aggregate research)","Accept":"application/json,*/*"})
 with urllib.request.urlopen(q,timeout=45) as r:
  b=r.read(50_000_001)
  if len(b)>50_000_000:raise ValueError("size bound")
  return b,{"url":url,"sha256":hashlib.sha256(b).hexdigest(),"retrieved_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"etag":r.headers.get("ETag"),"last_modified":r.headers.get("Last-Modified")}
def val(out,cc,field,x,src,year=None):
 if cc not in CODES or x is None or x=="" or x==[] or x=={}:return
 if isinstance(x,float) and not math.isfinite(x):return
 out.setdefault(cc,{})[field]=base.record(x,src,year)
def parse(name,b,profiles):
 out={};catalog={}
 iso3={v["iso_alpha3"]["value"]:k for k,v in profiles.items() if "iso_alpha3" in v}
 m49={int(v["iso_numeric"]["value"]):k for k,v in profiles.items() if "iso_numeric" in v and str(v["iso_numeric"]["value"]).isdigit()}
 if name=="un_wpp":
  with gzip.open(io.BytesIO(b),"rt",encoding="utf-8-sig") as f:
   for r in csv.DictReader(f):
    cc=r["ISO2_code"];year=int(r["Time"])
    if cc not in CODES or year not in (2025,2030,2050) or r["Variant"]!="Medium":continue
    for field,col,scale in [(f"un_population_{year}","TPopulation1July",1000),(f"un_median_age_{year}","MedianAgePop",1),(f"un_growth_pct_{year}","PopGrowthRate",1)]:
     try:x=float(r[col])*scale
     except (ValueError,TypeError):continue
     val(out,cc,field,x,name,year)
 elif name=="worldpop":
  j=json.loads(b); year=int(j["data_year"])
  for r in j["countries"]:
   cc=iso3.get(r["iso3"])
   for k,a in [("worldpop_population","total_population"),("worldpop_area_km2","area_km2"),("worldpop_admin_units","units")]:val(out,cc,k,r.get(a),name,year)
 elif name=="natural_earth":
  grouped=collections.defaultdict(list)
  for f in json.loads(b)["features"]:
   p=f["properties"];cc=p.get("ISO_A2_EH")
   if cc in CODES:grouped[cc].append(f)
  for cc,fs in grouped.items():
   # Polygon count is map-scale geometry only; not number of actual islands.
   polys=sum(len(f["geometry"]["coordinates"]) if f["geometry"]["type"]=="MultiPolygon" else 1 for f in fs if f.get("geometry"))
   val(out,cc,"ne_polygon_parts_50m",polys,name)
   for field,col in [("ne_subregion","SUBREGION"),("ne_admin_status_hint","TYPE"),("ne_region","REGION_UN"),("country_name_ja","NAME_JA"),("country_name_en","NAME_EN"),("ne_wikidata_id","WIKIDATAID")]:
    a=sorted({f["properties"].get(col) for f in fs if f["properties"].get(col)})
    if len(a)==1:val(out,cc,field,a[0],name)
 elif name=="ghsl":
  import openpyxl
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   files=[i for i in z.infolist() if i.filename.endswith(".xlsx") and i.file_size<20_000_000]
   if len(files)!=1:raise ValueError("GHSL archive schema")
   w=openpyxl.load_workbook(io.BytesIO(z.read(files[0])),read_only=True,data_only=True)
   try:
    for loc,label,year,cls,area,pop,built in w["Country_STATS_L1"].iter_rows(min_row=2,values_only=True):
     if year!=2025 or not isinstance(loc,int) or cls not in {"UC","UCL","RUR"}:continue
     cc=m49.get(loc)
     for field,x in [("area",area),("population",pop),("built_km2",built)]:val(out,cc,"ghsl_"+cls.lower()+"_"+field,x,name,year)
   finally:w.close()
  for cc,fields in out.items():
   def v(k):return fields.get(k,{}).get("value")
   pops=[v("ghsl_"+cls+"_population") for cls in ("uc","ucl","rur")]
   built=[v("ghsl_"+cls+"_built_km2") for cls in ("uc","ucl","rur")]
   if all(x is not None for x in pops) and sum(pops)>0:
    val(out,cc,"ghsl_city_population_share_pct",100*pops[0]/sum(pops),name,2025)
    val(out,cc,"ghsl_rural_population_share_pct",100*pops[2]/sum(pops),name,2025)
   if all(x is not None for x in built):val(out,cc,"ghsl_built_surface_km2",sum(built),name,2025)
 elif name=="geonames_cities":
  counts=collections.defaultdict(list)
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   info=z.getinfo("cities15000.txt")
   if info.file_size>50_000_000:raise ValueError("city archive too large")
   with z.open(info) as f:
    for r in csv.reader(io.TextIOWrapper(f,encoding="utf-8"),delimiter="\t"):
     if len(r)<19 or r[8] not in CODES:continue
     counts[r[8]].append(int(r[14]))
  for cc,ps in counts.items():
   val(out,cc,"geonames_cities15000_count",len(ps),name)
   val(out,cc,"geonames_largest_listed_city_population",max(ps),name)
   if sum(ps)>0:val(out,cc,"geonames_largest_city_share_of_listed_pct",100*max(ps)/sum(ps),name)
 elif name=="geofabrik":
  extracts=collections.defaultdict(list)
  for f in json.loads(b)["features"]:
   p=f["properties"]
   for cc in p.get("iso3166-1:alpha2",[]):
    if cc in CODES and p.get("urls",{}).get("pbf"):extracts[cc].append({"id":p["id"],"pbf":p["urls"]["pbf"]})
  for cc,ls in extracts.items():val(out,cc,"osm_extract_candidates",sorted(ls,key=lambda x:x["id"]),name)
 elif name=="iana":
  tz=collections.defaultdict(set)
  for line in b.decode().splitlines():
   if not line or line.startswith("#"):continue
   r=line.split("\t")
   if len(r)>=3:
    for cc in r[0].split(","):tz[cc].add(r[2])
  for cc,zones in tz.items():val(out,cc,"iana_timezones",sorted(zones),name)
 elif name=="wikidata":
  items=collections.defaultdict(lambda:collections.defaultdict(set))
  for row in json.loads(b)["results"]["bindings"]:
   cc=row["cc"]["value"];qid=row["item"]["value"].rsplit("/",1)[-1]
   langs=items[cc][qid]
   if "officialLabel" in row:langs.add(row["officialLabel"]["value"])
  for cc,entities in items.items():
   val(out,cc,"wikidata_entities",sorted(entities),name)
   if len(entities)==1:val(out,cc,"wikidata_official_language_candidates",sorted(next(iter(entities.values()))),name)
 elif name=="ourairports":
  dist=collections.defaultdict(collections.Counter)
  for r in csv.DictReader(io.StringIO(b.decode("utf-8-sig"))):
   if r["iso_country"] in CODES and r["type"] in {"small_airport","medium_airport","large_airport"}:dist[r["iso_country"]][r["type"]]+=1
  for cc,types in dist.items():
   val(out,cc,"ourairports_listed_airport_types",dict(types),name)
   val(out,cc,"ourairports_listed_airports",sum(types.values()),name)
 elif name=="un_households":
  import openpyxl
  w=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
  groups=collections.defaultdict(list)
  try:
   for r in w["HH size and composition 2022"].iter_rows(min_row=6,values_only=True):
    loc,date,value=r[1],r[3],r[4]
    if not isinstance(loc,int) or not isinstance(value,(int,float)) or value<=0:continue
    cc=m49.get(loc)
    if cc not in CODES:continue
    try:year=date.year if hasattr(date,"year") else int(str(date).split("/")[-1])
    except (ValueError,TypeError):continue
    if 1960<=year<=2022:groups[cc].append((year,float(value),str(r[2])))
  finally:w.close()
  for cc,ls in groups.items():
   year=max(r[0] for r in ls)
   rows=sorted({(v,src) for y,v,src in ls if y==year})
   val(out,cc,"un_household_size_latest_year_candidates",[{"value":v,"survey":src} for v,src in rows],name,year)
   values={v for v,src in rows}
   if len(values)==1:val(out,cc,"un_average_household_size",values.pop(),name,year)
 elif name=="libaddressinput":
  for line in b.decode("utf-8").splitlines():
   k,sep,v=line.partition("=")
   if not sep or not k.startswith("data/") or len(k)!=7 or k[5:] not in CODES:continue
   cc=k[5:];r=json.loads(v)
   for field,key in [("address_template_hint","fmt"),("international_address_template_hint","lfmt"),("address_required_components_hint","require"),("address_languages_hint","languages"),("address_default_language_hint","lang"),("address_admin_label_hint","state_name_type"),("address_locality_label_hint","locality_name_type"),("postal_regex_libaddress_hint","zip"),("postal_operator_lookup_url_hint","posturl"),("postal_label_hint","zip_name_type")]:
    val(out,cc,field,r.get(key),name)
   if r.get("sub_keys"):val(out,cc,"address_admin_subkey_count_hint",len(r["sub_keys"].split("~")),name)
 elif name=="overture":
  j=json.loads(b); catalog["release_links"]=[x["href"] for x in j["links"] if x["rel"]=="child"]
  if not catalog["release_links"]:raise ValueError("empty release catalog")
 elif name=="upu":
  if b"Postal Statistics" not in b:raise ValueError("UPU discovery page mismatch")
  catalog["statistics_page"]=SOURCES[name][0]
 else:raise ValueError(name)
 if not out and not catalog:raise ValueError("no valid records")
 return out,catalog

def job(name,profiles):
 url,terms,attribution=SOURCES[name]; b,md=get(url);out,catalog=parse(name,b,profiles)
 return name,out,{"retrievals":[md],"terms":terms,"attribution":attribution,"redistribution_review_required":True},catalog
def wbjob(field,indicator):
 # WDI GDP growth, like population growth, legitimately admits negative values.
 parse_field="population_growth_pct" if field=="gdp_growth_pct" else field
 name,out,md=base.wb_source(parse_field,indicator)
 if field!=parse_field:
  out={cc:{field:v[parse_field]} if parse_field in v else {} for cc,v in out.items()}
 return name,out,{"retrievals":md,"terms":base.TERMS["world_bank"],"attribution":"World Bank WDI and original indicator provider","redistribution_review_required":True},{}
def run(snapshot,previous=None):
 profiles=snapshot["profiles"]
 if set(profiles)!=CODES:raise ValueError("scope mismatch")
 import copy
 snapshot=copy.deepcopy(snapshot);profiles=snapshot["profiles"]
 snapshot["schema"]="country-stats-v0.2"; snapshot.setdefault("catalogs",{});snapshot["source_failures"]={}
 if previous:
  if set(previous["profiles"])!=CODES:raise ValueError("previous scope mismatch")
  # Retain past source-specific values if a new source fails; never silently mark fresh.
  for cc,fs in previous["profiles"].items():
   for k,v in fs.items():profiles[cc].setdefault(k,v)
  for k,v in previous["sources"].items():snapshot["sources"].setdefault(k,v)
  snapshot["catalogs"].update(previous.get("catalogs",{}))
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
  fs={pool.submit(job,n,profiles):n for n in SOURCES}
  fs.update({pool.submit(wbjob,k,v):"wb:"+v for k,v in EXTRA_WB.items()})
  for f in concurrent.futures.as_completed(fs):
   name=fs[f]
   try:n,fields,md,catalog=f.result()
   except Exception as exc:snapshot["source_failures"][name]=str(exc)[:350];print("FAIL",name,str(exc)[:120],flush=True);continue
   # Only replace source values after a successful schema/row parse.
   for p in profiles.values():
    for k in list(p):
     if p[k]["source"]==n:del p[k]
   base.merge(profiles,fields);snapshot["sources"][n]=md
   if catalog:snapshot["catalogs"][n]=catalog
   print("OK",name,sum(bool(v) for v in fields.values()),flush=True)
 snapshot["coverage"]=dict(collections.Counter(k for v in profiles.values() for k in v))
 return snapshot
def main():
 p=argparse.ArgumentParser(); p.add_argument("--out",required=True);p.add_argument("--base-snapshot");p.add_argument("--previous");args=p.parse_args()
 snap=json.loads(pathlib.Path(args.base_snapshot).read_text()) if args.base_snapshot else base.collect()
 previous=json.loads(pathlib.Path(args.previous).read_text()) if args.previous else None
 r=run(snap,previous);base.write_atomic(args.out,r)
 print(json.dumps({"regions":len(r["profiles"]),"fields":len(r["coverage"]),"values":sum(r["coverage"].values()),"sources":len(r["sources"]),"failures":r["source_failures"],"coverage":r["coverage"]},ensure_ascii=False,sort_keys=True))
if __name__=="__main__":main()
