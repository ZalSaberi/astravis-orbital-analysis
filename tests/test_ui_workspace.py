import json
import tempfile
import unittest
from pathlib import Path
from ui.workspace import PAGES,arguments,outputs,report_files,preview,report_path,model_metrics
from ui.theme import stylesheet

class WorkspaceTests(unittest.TestCase):
    def defaults(self,key): return {f[0]:f[2] for f in PAGES[key][2]}
    def test_commands_for_all_actions(self):
        for k,(_,_,_,actions) in PAGES.items():
            for _,a in actions:
                args=arguments(a,self.defaults(k)); self.assertTrue(args); self.assertTrue(args[0].endswith('.py') or args[0]=='-m')
    def test_passes_options(self):
        v=self.defaults('passes'); v.update(count=17,days=3,mask=20)
        a=arguments('passes',v); self.assertEqual(a[a.index('--count')+1],'17'); self.assertEqual(a[a.index('--days')+1],'3'); self.assertEqual(a[a.index('--threshold')+1],'20')
        self.assertIn('batch_17_3d_passes.csv',outputs('passes',v))
    def test_local_file_requires_start(self):
        v=self.defaults('passes'); v['file']='a b.tle'
        with self.assertRaises(ValueError): arguments('passes',v)
        v['start']='2014-01-23T00:00:00+00:00'; self.assertIn('a b.tle',arguments('passes',v))
    def test_catalog_path_single_argument(self):
        a=arguments('catalog',dict(search='ISS',file='D:/my folder/a.csv')); self.assertEqual(a[-1],'D:/my folder/a.csv')
    def test_ml_reuse(self): self.assertEqual(arguments('ml_reuse',{'mode':'full'}),['ml_demo.py','--mode','full','--reuse'])
    def test_validation_commands(self): self.assertEqual(arguments('self_check'),['validation_demo.py','self-check']); self.assertEqual(arguments('compute'),['validation_demo.py','compute'])
    def test_unknown_action(self):
        with self.assertRaises(ValueError): arguments('not a command')
    def test_report_discovery_and_preview(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); p=r/'output'; p.mkdir(); (p/'a.csv').write_text('x,y\n1,2\n3,4\n'); (p/'b.json').write_text('{"a":2}'); (p/'c.txt').write_text('ignored')
            self.assertEqual(report_files(r),['a.csv','b.json']); self.assertEqual(preview('a.csv',r,1),('table',(['x','y'],[['1','2']]))); self.assertEqual(preview('b.json',r),('json',{'a':2}))
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): report_path('../other.csv',Path(d))
    def test_svg(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); p=r/'output'; p.mkdir(); (p/'test.svg').write_text('<svg/>'); self.assertEqual(preview('test.svg',r),('svg',p/'test.svg'))
    def test_metrics_missing_and_real_values(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); self.assertEqual(model_metrics(r),[]); p=r/'output/ml/full'; p.mkdir(parents=True)
            (p/'metrics.json').write_text(json.dumps({'models':{n:{'mae_pp':i+1,'rmse_pp':i+2,'r2':.5} for i,n in enumerate(('mean','linear','random_forest'))}})); self.assertEqual(model_metrics(r)[-1],('random_forest',3.,4.,.5))
    def test_palette_tokens(self):
        for mode in ('dark','light'):
            s=stylesheet(mode); self.assertNotIn('@',s)
            for c in ('#443784','#322B71','#252266','#1C1B5A'): self.assertIn(c,s)
