import importlib.util, unittest, json, tempfile
from pathlib import Path
s=importlib.util.spec_from_file_location('sync',Path(__file__).with_name('country_profile_sync.py')); m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
 def wb(self, rows):return json.dumps([{'page':1,'pages':1},rows]).encode()
 def row(self,cc,val,year=2024,ind='SP.POP.GROW'):return {'country':{'id':cc},'indicator':{'id':ind},'date':str(year),'value':val}
 def test_negative_growth(self):
  d,_=m.parse_wb(self.wb([self.row('JP',-0.5)]),'population_growth_pct','SP.POP.GROW');self.assertEqual(d['JP']['population_growth_pct']['value'],-0.5)
 def test_null_and_aggregate(self):
  d,_=m.parse_wb(self.wb([self.row('JP',None),self.row('1W',1),self.row('US',0)]),'population_growth_pct','SP.POP.GROW');self.assertEqual(set(d),{'US'})
 def test_latest(self):
  d,_=m.parse_wb(self.wb([self.row('JP',10,2025),self.row('JP',8,2024)]),'population_growth_pct','SP.POP.GROW');self.assertEqual(d['JP']['population_growth_pct']['year'],2025)
 def test_percent_bounds(self):
  with self.assertRaises(ValueError):m.parse_wb(self.wb([self.row('JP',101)]),'urban_population_pct','SP.POP.GROW')
 def test_trade_over_100(self):
  d,_=m.parse_wb(self.wb([self.row('JP',200)]),'trade_pct_gdp','SP.POP.GROW');self.assertEqual(d['JP']['trade_pct_gdp']['value'],200)
 def test_merge_older(self):
  d={'JP':{'x':m.record(1,'a',2025)}};m.merge(d,{'JP':{'x':m.record(2,'a',2024)}});self.assertEqual(d['JP']['x']['value'],1)
 def test_atomic_and_scope(self):
  self.assertEqual(len(m.CODES),250)
  with tempfile.TemporaryDirectory() as f:
   p=Path(f)/'x.json';m.write_atomic(p,{'x':1});self.assertEqual(json.loads(p.read_text()),{'x':1})
if __name__=='__main__': unittest.main()
