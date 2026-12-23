import csv,json,tempfile,unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from batch import BatchResult,SatelliteResult,covered_seconds
from core import Window,Pass
from demo import ISS,START
from emergency import inputs,scenario,analyze
from emergency_demo import generate,FILES
from ui.workspace import PAGES,arguments,outputs
from ui.charts import views
from ui import runs
from catalog import Catalog


def fake_batch(elements,station,start,end,mask):
    from catalog import serialize
    rows=[]
    for i,e in enumerate(elements):
        a=start+timedelta(seconds=i*30);b=a+timedelta(seconds=60)
        rows.append(SatelliteResult(serialize(e)[0],e.name,(Pass(Window(a,b),a+timedelta(seconds=30),mask+1),),False))
    return BatchResult(tuple(rows),covered_seconds((p.window for r in rows for p in r.passes),start,end),(end-start).total_seconds())

def empty_batch(elements,station,start,end,mask):
    from catalog import serialize
    return BatchResult(tuple(SatelliteResult(serialize(e)[0],e.name,(),False) for e in elements),0,(end-start).total_seconds())

class EmergencyTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def report(self,**kwargs):
        return generate(output=self.root/'output',count=2,grid=3,batch_runner=fake_batch,**kwargs)
    def test_synthetic_provenance(self):
        els,start,end,meta=inputs('synthetic',2);self.assertEqual(start,ISS.epoch);self.assertEqual(meta['data_kind'],'synthetic');self.assertEqual(len(meta['satellites']),2);self.assertTrue(all(e.name.startswith('SYNTHETIC') for e in els))
    def test_local_historical_and_stale(self):
        f=self.root/'iss.tle';f.write_text('\n'.join((ISS.name,ISS.line1,ISS.line2))+'\n')
        with patch('emergency.synthetic_elements',side_effect=AssertionError('fallback')):
            els,start,end,meta=inputs('local_file',1,f,START.isoformat());self.assertEqual(els,[ISS]);self.assertEqual(meta['data_kind'],'local_file');self.assertEqual(len(meta['input_sha256']),64)
            with self.assertRaises(ValueError):inputs('local_file',1,f,(START+timedelta(days=10)).isoformat())
            with self.assertRaises(ValueError):inputs('local_file',1,f,'2014-01-23T00:00:00')
            with self.assertRaises(ValueError):inputs('local_file',2,f,START.isoformat())
    def test_explicit_mode(self):
        for args in [('local_file',1,None,START),('synthetic',1,None,START),('other',1,None,None)]:
            with self.assertRaises(ValueError):inputs(*args)
    def test_site_grid_and_bounds(self):
        s,p=scenario(36.3,59.6,.25,3);self.assertEqual(len(s),3);self.assertEqual(len(p),9)
        for args in [(89,0,1,3),(0,179.5,1,3),(0,0,.1,6),(0,0,float('nan'),3)]:
            with self.assertRaises(ValueError):scenario(*args)
    def test_coverage_union_and_report(self):
        m=self.report();self.assertAlmostEqual(m['weighted_mean_percent'],90/86400*100);self.assertAlmostEqual(m['all_samples_percent'],m['weighted_mean_percent']);self.assertFalse(m['formal_acceptance']);self.assertEqual(m['sites'][0]['max_gap_s'],86310)
        self.assertEqual(set(x.name for x in (self.root/'output').iterdir()),set(FILES));self.assertEqual(len(m['satellites']),2)
        with (self.root/'output/emergency_passes.csv').open() as f:self.assertEqual(len(list(csv.DictReader(f))),6)
        ET.parse(self.root/'output/emergency_heatmap.svg')
    def test_zero_coverage_and_header(self):
        m=generate(output=self.root/'output',count=1,grid=1,batch_runner=empty_batch);self.assertEqual(m['weighted_mean_percent'],0);self.assertIsNone(m['sites'][0]['first_access_utc']);self.assertEqual(m['sites'][0]['max_gap_s'],86400)
        self.assertEqual(len((self.root/'output/emergency_windows.csv').read_text().splitlines()),1)
    def test_progress_and_cache(self):
        e,a,b,_=inputs('synthetic',2);sites,points=scenario(0,0,.25,1);calls=[]
        def runner(*args):calls.append(args[1]);return fake_batch(*args)
        progress=[];analyze(e,sites,points,a,b,10,batch_runner=runner,progress=lambda i,n:progress.append((i,n)))
        self.assertEqual(len(calls),3);self.assertEqual(progress[-1],(3,3))
    def test_failure_no_output(self):
        def fail(*a):raise RuntimeError('engine stopped')
        with self.assertRaises(RuntimeError):generate(output=self.root/'output',count=1,grid=1,batch_runner=fail)
        self.assertFalse((self.root/'output').exists())
    def test_chart_views(self):
        self.report();charts=dict(views('emergency',{},self.root));self.assertEqual(len(charts),7)
        for svg in charts.values():ET.fromstring(svg)
        self.assertIn('synthetic',charts['Research overview']);self.assertIn('No',charts['Research overview'].replace('no','No'))
    def test_workspace_archive(self):
        v={f[0]:f[2] for f in PAGES['emergency'][2]};self.assertIn('emergency_demo.py',arguments('emergency',v));self.assertEqual(set(outputs('emergency',v)),set(FILES));self.assertIn('emergency',runs.ISOLATED)
        v['mode']='local_file'
        with self.assertRaises(ValueError):arguments('emergency',v)
    def test_catalog_summary(self):
        db=Catalog(self.root/'data/catalog.sqlite3');db.add([ISS],'historical');a=dict(views('catalog',{'search':'36564'},self.root));self.assertIn('No matching satellite',a['Search summary']);b=dict(views('catalog',{'search':'25544'},self.root));self.assertIn('TLE: 1',b['Search summary']);self.assertNotIn('No matching satellite',b['Search summary']);ET.fromstring(b['Search summary'])
    def test_local_report_no_fallback(self):
        f=self.root/'iss.tle';f.write_text('\n'.join((ISS.name,ISS.line1,ISS.line2))+'\n')
        with patch('emergency.synthetic_elements',side_effect=AssertionError('fallback')):
            m=generate(mode='local_file',count=1,grid=1,file=f,start=START.isoformat(),output=self.root/'output',batch_runner=fake_batch)
        self.assertEqual(m['data_kind'],'local_file');self.assertEqual(m['satellites'][0]['id'],25544);self.assertEqual(m['satellite_count'],1)

try:
    import skyfield
except ImportError:skyfield=None
@unittest.skipIf(skyfield is None,'Skyfield not installed')
class EmergencyPhysicsTests(unittest.TestCase):
    def test_real_engine(self):
        with tempfile.TemporaryDirectory() as d:
            m=generate(count=2,grid=1,output=d);self.assertGreaterEqual(m['weighted_mean_percent'],0);self.assertLessEqual(m['weighted_mean_percent'],100);self.assertTrue((Path(d)/FILES[0]).exists())

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:QApplication=None
@unittest.skipIf(QApplication is None,'PyQt6 not installed')
class EmergencyQtTests(unittest.TestCase):
    def test_page_and_local_catalog_visuals(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from ui.main_window import MainWindow
        from PyQt6.QtWidgets import QScrollArea
        app=QApplication.instance() or QApplication([]);w=MainWindow();w.show()
        try:
            w.navigate('emergency');app.processEvents();self.assertNotIsInstance(w.stack.currentWidget(),QScrollArea)
            self.assertEqual(w.forms['emergency']['mode'].currentText(),'synthetic');self.assertEqual(w.result_tabs['emergency'].count(),3)
            w.navigate('catalog');self.assertTrue(w.chart_controls['catalog'][1].renderer().isValid())
        finally:w.close()
