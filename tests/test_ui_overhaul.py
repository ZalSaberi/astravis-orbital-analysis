import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from ui import runs
from ui.workspace import ROOT,report_files,arguments,PAGES
from ui.map_charts import map_svg,land
from ml_predict import fit_model,infer,predict
from ml_engine import make_cases, Sample,write_dataset

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def complete(self,values):
        run,digest=runs.create(self.root,'passes',values); (run/'output').mkdir();(run/'output'/'x.csv').write_text('x\n1\n');runs.finish(run,'passes',values,digest,['x.csv']);return run
    def test_scenario_identity(self):
        a={'count':50,'days':1,'lat':36.};b=dict(a,lat=35.)
        folder=self.complete(a); self.assertEqual(runs.latest(self.root,'passes',a),folder); self.assertIsNone(runs.latest(self.root,'passes',b))
        other=self.complete(b); self.assertNotEqual(folder,other);self.assertEqual(runs.latest(self.root,'passes',a),folder)
    def test_tamper(self):
        v={'mask':10};run=self.complete(v);(run/'output/x.csv').write_text('modified');self.assertIsNone(runs.latest(self.root,'passes',v))
    def test_unfinished_hidden(self):
        v={'mask':20};run,d=runs.create(self.root,'passes',v);(run/'output').mkdir();(run/'output/a.csv').write_text('a\n1');self.assertIsNone(runs.latest(self.root,'passes',v));self.assertEqual(report_files(self.root),[])
        with self.assertRaises(ValueError):runs.finish(run,'passes',v,d,['missing.csv'])
    def test_input_hash(self):
        p=self.root/'elements.tle';p.write_text('a');v={'file':str(p)};a=runs.signature('passes',v);p.write_text('b');self.assertNotEqual(a,runs.signature('passes',v))
    def test_catalog_record_identity(self):
        from catalog import Catalog
        from demo import ISS
        db=Catalog(self.root/'data/catalog.sqlite3');db.add([ISS],'fixture');v={'id':25544,'record':0};d=runs.signature('orbit',v,self.root)
        self.assertEqual(d,runs.signature('orbit',v,self.root));self.assertNotEqual(d,runs.signature('orbit',{'id':0},self.root))
    def test_region_command(self):
        v={f[0]:f[2] for f in PAGES['coverage'][2]};a=arguments('coverage',v);self.assertIn('--north',a);self.assertEqual(float(a[a.index('--north')+1]),v['north'])

class ModelCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.dataset=cls.root/'dataset.csv';cls.model=cls.root/'forest.json';cls.cases=make_cases();cls.samples=tuple(Sample(c,30+.02*(c.altitude_km-450)+c.count-c.mask_deg) for c in cls.cases);write_dataset(cls.dataset,cls.samples);cls.data=fit_model(cls.dataset,cls.model)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_cache_parity_with_sklearn(self):
        import numpy as np
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.model_selection import GroupShuffleSplit
        x=np.array([c.features() for c in self.cases]);y=np.array([s.coverage_percent for s in self.samples]);groups=[c.group for c in self.cases];tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(x,y,groups));rf=RandomForestRegressor(n_estimators=100,min_samples_leaf=2,random_state=42,n_jobs=1).fit(x[tr],y[tr]);expected=rf.predict(x[te]);actual=[infer(self.data,self.cases[i]) for i in te];np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-10)
    def test_cached_no_fit_or_simulate(self):
        with patch('ml_predict.fit_model',side_effect=AssertionError('unexpected fit')),patch('ml_predict.simulate',side_effect=AssertionError('unexpected simulation')):
            r=predict(self.dataset,self.model,self.cases[0]);self.assertTrue(0<=r['estimated_percent']<=100);self.assertIsNone(r['physics_percent'])
    def test_optional_physics(self):
        with patch('ml_predict.simulate',return_value=Sample(self.cases[0],42)):
            r=predict(self.dataset,self.model,self.cases[0],True);self.assertAlmostEqual(r['delta_pp'],r['estimated_percent']-42)
    def test_malformed_forest(self):
        with self.assertRaises(ValueError):infer({'schema':0},self.cases[0])
    def test_dataset_changed(self):
        copy=self.root/'modified.csv';copy.write_bytes(self.dataset.read_bytes()+b'\n');copy.with_suffix('.meta.json').write_bytes(self.dataset.with_suffix('.meta.json').read_bytes())
        with self.assertRaises(ValueError):predict(copy,self.model,self.cases[0])

class VisualTests(unittest.TestCase):
    def test_map_land(self):
        self.assertGreater(len(land()),100);svg=map_svg('World','Approximate',[('Path',[(179,1),(-179,2)])]);ET.fromstring(svg);self.assertIn('Natural Earth',svg)
    def test_region_scales(self):
        cells=[dict(south=35,west=50,north=36,east=51,coverage_percent=20),dict(south=36,west=50,north=37,east=51,coverage_percent=21)];a=map_svg('Coverage','Test',[],cells=cells);b=map_svg('Coverage','Test',[],cells=cells,relative=True);ET.fromstring(a);ET.fromstring(b);self.assertIn('absolute 0',a);self.assertIn('relative scale',b);self.assertNotEqual(a,b)
    def test_banner_asset(self):
        self.assertTrue((ROOT/'assets/hero.webp').read_bytes().startswith(b'RIFF'))
    def test_font_installer_does_not_bundle_fonts(self):
        from install_fonts import FILES
        self.assertEqual(set(FILES),{'inter','spacegrotesk','jetbrainsmono'})
