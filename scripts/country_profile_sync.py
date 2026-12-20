#!/usr/bin/env python3
"""Independent, source-versioned country statistics snapshot; standard library only."""
import argparse
import concurrent.futures
import csv
import datetime as dt
import hashlib
import io
import json
import math
import pathlib
import tempfile
import time
import urllib.request

CODES = set(("AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW XK").split())
GEONAMES = "https://download.geonames.org/export/dump/countryInfo.txt"
CLDR = "https://raw.githubusercontent.com/unicode-org/cldr-json/48.0.0/cldr-json/cldr-core/supplemental/territoryInfo.json"
WB = "https://api.worldbank.org/v2/country/all/indicator/"
INDICATORS = {
    "population": "SP.POP.TOTL",
    "population_growth_pct": "SP.POP.GROW",
    "land_area_km2": "AG.LND.TOTL.K2",
    "surface_area_km2": "AG.SRF.TOTL.K2",
    "population_density_per_km2": "EN.POP.DNST",
    "urban_population_pct": "SP.URB.TOTL.IN.ZS",
    "rural_population_pct": "SP.RUR.TOTL.ZS",
    "gdp_current_usd": "NY.GDP.MKTP.CD",
    "gdp_per_capita_current_usd": "NY.GDP.PCAP.CD",
    "internet_users_pct": "IT.NET.USER.ZS",
    "mobile_subscriptions_per_100": "IT.CEL.SETS.P2",
    "electricity_access_pct": "EG.ELC.ACCS.ZS",
    "forest_area_pct": "AG.LND.FRST.ZS",
    "trade_pct_gdp": "NE.TRD.GNFS.ZS",
}
GN_FIELDS = {
    "country_name": 4, "capital": 5, "area_km2_unspecified": 6,
    "population_unversioned": 7, "continent": 8, "currency_code": 10,
    "currency_name": 11, "phone_prefix": 12, "postal_format_hint": 13,
    "postal_regex_hint": 14, "language_locale_hint": 15,
    "geoname_id": 16, "neighbor_codes_hint": 17, "iso_alpha3": 1,
    "iso_numeric": 2,
}
TERMS = {
    "geonames": "https://www.geonames.org/export/",
    "cldr": "https://www.unicode.org/license.txt",
    "world_bank": "https://data.worldbank.org/summary-terms-of-use",
}

def fetch(url):
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"CountryProfileResearch/0.1 (aggregate data)"})
            with urllib.request.urlopen(req, timeout=25) as response:
                body = response.read(10_000_001)
                if len(body) > 10_000_000:
                    raise ValueError("response exceeds size bound")
                return body, {
                    "url": url, "sha256": hashlib.sha256(body).hexdigest(),
                    "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "etag": response.headers.get("ETag"),
                    "last_modified": response.headers.get("Last-Modified"),
                }
        except (OSError, ValueError) as exc:
            last = exc
            time.sleep(attempt + 1)
    raise RuntimeError(f"source failed: {url}: {last}")

def record(value, source, year=None):
    return {"value": value, "source": source, "year": year}

def numeric(value):
    if isinstance(value, bool) or not isinstance(value,(int,float)):
        raise ValueError("expected number")
    if not math.isfinite(value):
        raise ValueError("non-finite number")
    return value

def parse_geonames(body):
    out = {}
    for row in csv.reader(io.StringIO(body.decode("utf-8-sig")), delimiter="\t"):
        if not row or row[0].startswith("#") or row[0] not in CODES:
            continue
        if len(row) < 18 or row[0] in out:
            raise ValueError("malformed/duplicate GeoNames row")
        values = {}
        for field, index in GN_FIELDS.items():
            raw = row[index]
            if not raw:
                continue
            if field == "area_km2_unspecified":
                raw = float(raw)
                if not math.isfinite(raw) or raw <= 0:
                    continue
            elif field == "population_unversioned":
                raw = int(raw)
                if raw < 0:
                    raise ValueError("negative population")
                # GeoNames zero can be an unmeasured value, never promote it.
                if raw == 0:
                    continue
            elif field in ("language_locale_hint","neighbor_codes_hint"):
                raw = [x for x in raw.split(",") if x]
            values[field] = record(raw, "geonames")
        out[row[0]] = values
    if len(out) < 200:
        raise ValueError("unexpectedly small GeoNames coverage")
    return out

def parse_cldr(body):
    obj = json.loads(body)["supplemental"]["territoryInfo"]
    out = {}
    for cc, item in obj.items():
        if cc not in CODES:
            continue
        langs = item.get("languagePopulation", {})
        if langs:
            # Preserve CLDR's own approximate functional-language definitions.
            values = {}
            for lang, info in langs.items():
                values[lang] = {k.removeprefix("_"): v for k,v in info.items()
                    if k in ("_populationPercent","_officialStatus","_literacyPercent","_writingPercent")}
            out[cc] = {"cldr_language_estimates":record(values,"cldr")}
    if len(out) < 150:
        raise ValueError("unexpectedly small CLDR coverage")
    return out

def parse_wb(body, field, indicator, page=1):
    obj = json.loads(body)
    if not isinstance(obj,list) or len(obj)!=2 or not isinstance(obj[1],list):
        raise ValueError("invalid World Bank response")
    meta, rows = obj
    if int(meta["page"]) != page:
        raise ValueError("unexpected World Bank page")
    out = {}
    for row in rows:
        cc = row.get("country",{}).get("id")
        if cc not in CODES or row.get("value") is None:
            continue
        if row["indicator"]["id"] != indicator:
            raise ValueError("wrong indicator")
        year = int(row["date"])
        val = numeric(row["value"])
        if field in {"urban_population_pct","rural_population_pct","internet_users_pct","electricity_access_pct","forest_area_pct"} and not 0 <= val <= 100:
            raise ValueError("invalid percentage")
        if field not in ("population_growth_pct","trade_pct_gdp") and val < 0:
            raise ValueError("negative value")
        if cc not in out or out[cc][field]["year"] < year:
            out[cc] = {field:record(val, "wb:"+indicator, year)}
    return out,int(meta["pages"])

def merge(dest, update):
    for cc, fields in update.items():
        for k,v in fields.items():
            if cc not in dest:
                raise ValueError("unknown scope")
            old = dest[cc].get(k)
            if old and old["year"] is not None and v["year"] is not None and old["year"]>v["year"]:
                continue
            dest[cc][k] = v

def wb_source(field, indicator):
    result = {cc:{} for cc in CODES}
    metadata = []
    page = 1
    while True:
        url = WB+indicator+"?format=json&mrnev=1&per_page=400&page="+str(page)
        body, md = fetch(url)
        records,pages = parse_wb(body,field,indicator,page)
        merge(result,records)
        metadata.append(md)
        if page >= pages:
            break
        page += 1
        if page>10:
            raise ValueError("unexpected World Bank pagination")
    if not any(result.values()):
        raise ValueError("empty indicator")
    return "wb:"+indicator,result,metadata

def collect():
    profiles = {cc:{} for cc in sorted(CODES)}
    sources = {}
    jobs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        def single(name,url,parser):
            body, md = fetch(url)
            return name,parser(body),[md]
        jobs += [pool.submit(single,"geonames",GEONAMES,parse_geonames),
                 pool.submit(single,"cldr",CLDR,parse_cldr)]
        jobs += [pool.submit(wb_source,k,v) for k,v in INDICATORS.items()]
        # Failure is fatal: never replace last good snapshot with partial scrape.
        for job in concurrent.futures.as_completed(jobs):
            name, values, metadata = job.result()
            merge(profiles,values)
            terms_key = "world_bank" if name.startswith("wb:") else name
            sources[name] = {"retrievals":metadata,"terms":TERMS[terms_key],
                "redistribution_review_required": True,
                "attribution": {"geonames":"GeoNames (CC BY)",
                    "cldr":"Unicode CLDR 48.0.0 (Unicode license; preserve notices)",
                    "world_bank":"World Bank: World Development Indicators; original indicator provider may have additional terms"}[terms_key]}
    counts = {}
    for fields in profiles.values():
        for key in fields:
            counts[key] = counts.get(key,0)+1
    return {"schema":"country-stats-v0.1","scope":"ISO alpha-2 + XK; aligned to AddressQL core",
            "source_policy":"Local research only pending redistribution review; hints are not official postal or address-language facts",
            "sources":sources,"coverage":counts,"profiles":profiles}

def write_atomic(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as out:
        tmp = pathlib.Path(out.name)
        json.dump(obj,out,ensure_ascii=False,sort_keys=True,separators=(",",":"))
        out.write("\n")
    tmp.replace(path)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,help="Local snapshot outside tracked source tree")
    args = p.parse_args()
    snap = collect()
    assert len(snap["profiles"]) == 250
    write_atomic(args.out,snap)
    print(json.dumps({"regions":len(snap["profiles"]),"sources":len(snap["sources"]),
        "coverage":snap["coverage"]},sort_keys=True,ensure_ascii=False))

if __name__ == "__main__":
    main()
