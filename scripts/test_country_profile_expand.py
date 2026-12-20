import unittest,json
import country_profile_expand as e
class Tests(unittest.TestCase):
 def test_wikidata_duplicate(self):
  row=lambda q,l:{"cc":{"value":"JP"},"item":{"value":q},"officialLabel":{"value":l}}
  out,_=e.parse("wikidata",json.dumps({"results":{"bindings":[row("Q1","Japanese"),row("Q2","English")]}}).encode(),{})
  self.assertNotIn("wikidata_official_language_candidates",out["JP"])
 def test_iana_multiple(self):
  out,_=e.parse("iana",b"JP,KR\t+0\tAsia/Test\n",{})
  self.assertEqual(out["JP"]["iana_timezones"]["value"],["Asia/Test"]);self.assertIn("KR",out)
 def test_libaddress_exact_country(self):
  raw=b'data/JP={"fmt":"%A","require":"A"}\ndata/JP/Other={"fmt":"ignore"}\n'
  out,_=e.parse("libaddressinput",raw,{})
  self.assertEqual(out["JP"]["address_template_hint"]["value"],"%A")
 def test_worldpop_year(self):
  b=json.dumps({"data_year":2025,"countries":[{"iso3":"JPN","total_population":10,"area_km2":2,"units":1}]}).encode()
  out,_=e.parse("worldpop",b,{"JP":{"iso_alpha3":{"value":"JPN"}}})
  self.assertEqual(out["JP"]["worldpop_population"]["year"],2025)
if __name__=='__main__':unittest.main()
