"""Presentation regression tests. All fixture bytes are artificial, not orbital evidence."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree
from ui.phase15_display import load_phase15, phase15_state, reference_rows, maximum_discrepancy, PASS, TIMING, READY
from ui.charts import views
from ui.workspace import arguments, outputs


class Phase15DisplayTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name); self.f=self.root/'output/phase15'; self.f.mkdir(parents=True)
        self.make_fixture()

    def write(self,name,data):
        path=self.f/name
        path.write_text(json.dumps(data) if isinstance(data,dict) else data,encoding='utf-8')
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def make_fixture(self):
        ids=list(range(50)); m={'station':{'latitude_deg':0,'longitude_deg':0,'height_m':0},'start_utc':'2014-01-20T00:00:00Z','end_utc':'2014-01-21T00:00:00Z','cases':[{'mask_deg':mask} for _ in ids for mask in (10,30)]}
        mh=self.write('manifest.json',m)
        p={'source_file':'source.csv','source_sha256':self.write('source.csv','test only'),'reference_tle_sha256':self.write('reference_elements.tle','test-only TLE placeholder'),'manifest_sha256':mh,'orekit_cases_sha256':self.write('orekit_cases.tsv','test-only cases'),'selected':[{'id':i} for i in ids],'source_confirmed_by_operator':True}
        self.write('dataset_provenance.json',p)
        ph=self.write('astravis.csv','test prediction bytes'); self.write('astravis.meta.json',{'manifest_sha256':mh,'csv_sha256':ph})
        refs={}
        for stem,h in [('astravis',ph),('stk',self.write('stk.csv','test STK bytes')),('orekit',self.write('orekit.csv','test Orekit bytes'))]:
            self.write(stem+'.peaks.csv.meta.json',{'manifest_sha256':mh,'windows_sha256':h,'peaks_sha256':self.write(stem+'.peaks.csv','test '+stem+' peaks')})
            if stem=='astravis': continue
            name='STK' if stem=='stk' else 'Orekit'
            meta={'provider':name,'version':'test','manifest_sha256':mh,'csv_sha256':h,'settings_confirmed_by_operator':True}
            self.write(stem+'.csv.meta.json',meta)
            r={'status':PASS,'case_count':100,'matched':40,'predicted_windows':40,'reference_windows':40,'missed':0,'extra':0,'ambiguous_rows':0,'boundary_mismatches':0,'full_matched_passes':40,'sample_requirement_met':True,'threshold_s':30,'aos':{'max_abs_s':0.42 if stem=='stk' else 0.41},'los':{'max_abs_s':0.3},'duration_error_s':{'rmse':0.1},'peak_error_deg':{'rmse':0.01},'peak_status':'REPORTED','reference_provenance':meta}
            refs[name]=r; self.write(stem+'_report.json',r)
        times=[.1,.2,.3,.4,.5]
        b={'data_kind':'local_file','satellite_ids':ids,'manifest_sha256':mh,'dataset_sha256':p['reference_tle_sha256'],'station':m['station'],'start_utc':m['start_utc'],'end_utc':m['end_utc'],'count':50,'days':1,'runs':5,'threshold_deg':10,'age_warning_count':0,'seconds':times,'max_seconds':max(times)}
        bh=self.write('benchmark.json',b)
        self.report={'schema':1,'formal_acceptance':False,'dataset_kind':'historical_tle','prediction_status':'VERIFIED_FILE','phase15_dataset':p,'manifest_sha256':mh,'astravis_sha256':ph,'references':refs,'benchmark':{'status':TIMING,'sha256':bh,'seconds':times,'max_seconds':max(times),'target_met':True},'status':READY}
        self.write('phase15_acceptance.json',self.report)

    def test_read_only_and_metrics(self):
        before={p.name:p.read_bytes() for p in self.f.iterdir()}
        r=load_phase15(self.root)
        self.assertEqual(maximum_discrepancy(r),.42); self.assertEqual(reference_rows(r)[0][2],40)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.f.iterdir()})

    def test_stale_reference(self):
        self.write('stk.csv','changed'); self.assertIsNone(phase15_state(self.root)[0])

    def test_stale_peak(self):
        self.write('orekit.peaks.csv','changed'); self.assertIsNone(phase15_state(self.root)[0])

    def test_stale_benchmark(self):
        self.write('benchmark.json',{}); self.assertIsNone(phase15_state(self.root)[0])

    def test_missing_source(self):
        (self.f/'source.csv').unlink(); self.assertIsNone(phase15_state(self.root)[0])

    def test_claim_inconsistent(self):
        self.report['references']['STK']['aos']['max_abs_s']=99
        self.write('phase15_acceptance.json',self.report); self.assertIsNone(phase15_state(self.root)[0])

    def test_formal_acceptance_not_inferred(self):
        self.report['formal_acceptance']=True; self.write('phase15_acceptance.json',self.report)
        self.assertIsNone(phase15_state(self.root)[0])

    def test_charts_in_both_themes(self):
        # Legacy chart can import the scientific engine; this test targets new chart functions only.
        from unittest.mock import patch
        import sys,types
        legacy=types.ModuleType('scientific_acceptance'); legacy.audit=lambda f: {'references':{},'benchmark':{'status':'MISSING'},'status':'EVIDENCE_INCOMPLETE'}
        val=types.ModuleType('validation'); val.digest=lambda p: ''
        with patch.dict(sys.modules,{'scientific_acceptance':legacy,'validation':val}):
            for light in (False,True):
                charts=dict(views('validation',{},self.root,light=light))
                for name,svg in charts.items(): ElementTree.fromstring(svg)
                self.assertIn('0.420000 s',charts['Phase 15 · scientific dashboard'])
                self.assertIn('0.500000 s',charts['Phase 15 · scientific dashboard'])
                self.assertIn('no formal acceptance',charts['Phase 15 · scientific dashboard'])
            self.write('stk.csv','changed')
            charts=dict(views('validation',{},self.root)); self.assertIn('evidence unavailable',charts['Phase 15 · scientific dashboard']); self.assertNotIn('Phase 15 · timing discrepancies',charts)

    def test_audit_action(self):
        self.assertEqual(arguments('phase15_audit'),['phase15.py','audit'])
        self.assertEqual(outputs('phase15_audit',{}),['phase15/phase15_acceptance.json','phase15/phase15_summary.csv'])
