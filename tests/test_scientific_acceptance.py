import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import timedelta
from demo import ISS, STATION, START, END
from validation import make_manifest, write_json, write_windows, digest, seal, Interval, iso
from scientific_acceptance import audit, benchmark_check, peak_path, seal_peaks, PEAK_FIELDS

class ScientificAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.f=Path(self.tmp.name)
        self.mp=self.f/'manifest.json'; self.p=self.f/'astravis.csv'; self.s=self.f/'stk.csv'; self.o=self.f/'orekit.csv'
        self.m=make_manifest([ISS],STATION,START,END,masks=(10,),kind='historical_tle')
        self.cid=self.m['cases'][0]['case_id']; self.a=START+timedelta(hours=1); self.b=self.a+timedelta(minutes=3)
        write_json(self.mp,self.m); self.pred={self.cid:[Interval(self.a,self.b)]}; self.ref={self.cid:[Interval(self.a+timedelta(seconds=2),self.b-timedelta(seconds=3))]}
        write_windows(self.p,self.pred); write_json(self.f/'astravis.meta.json',{'manifest_sha256':digest(self.mp),'csv_sha256':digest(self.p)})
    def reference(self,path=None,provider='STK',windows=None):
        path=path or self.s; write_windows(path,windows or self.ref); seal(self.mp,path,Path(str(path)+'.meta.json'),provider,'test fixture','Artificial test data only')
    def peaks(self,path,windows,v):
        with peak_path(path).open('w',newline='') as f:
            w=csv.writer(f); w.writerow(PEAK_FIELDS)
            for cid, ws in windows.items():
                for p in ws:w.writerow((cid,iso(p.start),iso(p.end),v))
        seal_peaks(self.mp,path)
    def test_missing(self):
        r=audit(self.f); self.assertEqual(r['status'],'EVIDENCE_INCOMPLETE'); self.assertFalse(r['formal_acceptance'])
    def test_duration(self):
        self.reference(); r=audit(self.f)['references']['STK']; self.assertEqual(r['duration_error_s']['rmse'],5); self.assertEqual(r['status'],'INSUFFICIENT_SAMPLE')
    def test_peak(self):
        self.reference(); self.peaks(self.p,self.pred,50); self.peaks(self.s,self.ref,48); r=audit(self.f)['references']['STK']; self.assertEqual(r['peak_error_deg']['rmse'],2); self.assertEqual(r['peak_status'],'REPORTED')
    def test_peak_tamper(self):
        self.reference(); self.peaks(self.p,self.pred,50); self.peaks(self.s,self.ref,48); peak_path(self.s).write_text('tampered'); self.assertEqual(audit(self.f)['references']['STK']['peak_status'],'INVALID')
    def test_missing_peak_row(self):
        peak_path(self.p).write_text(','.join(PEAK_FIELDS)+'\n'); self.assertRaises(ValueError,seal_peaks,self.mp,self.p)
    def test_self_reference(self):
        self.reference(windows=self.pred); self.assertEqual(audit(self.f)['references']['STK']['status'],'INVALID')
    def test_provider_mismatch(self):
        self.reference(provider='Orekit'); self.assertEqual(audit(self.f)['references']['STK']['status'],'INVALID')
    def test_prediction_tamper(self):
        self.reference(); self.p.write_text('broken'); self.assertEqual(audit(self.f)['references']['STK']['status'],'BLOCKED_BY_PREDICTION')
    def test_reference_tamper(self):
        self.reference(); self.s.write_text('broken'); self.assertEqual(audit(self.f)['status'],'REVIEW_REQUIRED')
    def test_benchmark(self):
        p=self.f/'batch.json'; r=dict(count=50,days=1,runs=5,threshold_deg=10,satellite_ids=list(range(50)),seconds=[1,2,3,4,5],max_seconds=5,age_warning_count=0,start_utc=iso(START),end_utc=iso(END),data_kind='synthetic',dataset_sha256='a'*64,python='3.12',os='test',versions={'skyfield':'1.53'}); write_json(p,r); self.assertEqual(benchmark_check(p)['status'],'SYNTHETIC_ONLY'); r['max_seconds']=4; write_json(p,r); self.assertEqual(benchmark_check(p)['status'],'INVALID')
    def test_dashboard(self):
        from ui.charts import views
        from xml.etree import ElementTree
        chart=dict(views('validation',{},self.f))['Acceptance dashboard']; ElementTree.fromstring(chart); self.assertIn('EVIDENCE_INCOMPLETE',chart)

if __name__=='__main__': unittest.main()
