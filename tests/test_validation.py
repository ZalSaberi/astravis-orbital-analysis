import csv
import unittest
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from demo import ISS, STATION, START, END
from batch import synthetic_elements
from validation import (Interval, make_manifest, load_manifest, write_json, read_json,
                        write_windows, read_windows, compare, seal, verify_seal, metrics, utc)
from validation_demo import prepare, self_check


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
        self.m=make_manifest([ISS],STATION,START,END,masks=(30,))
        self.cid=self.m['cases'][0]['case_id']
        self.a=START+timedelta(hours=1); self.b=self.a+timedelta(minutes=5)
        self.p=Interval(self.a,self.b)
        self.mp=self.folder/'manifest.json'; write_json(self.mp,self.m)
        self.csv=self.folder/'ref.csv'; self.meta=self.folder/'meta.json'

    def compare_one(self,p,r,provider='STK'):
        return compare(self.m,{self.cid:p},{self.cid:r},provider)[0]

    def test_signed_metrics(self):
        r=self.compare_one([self.p],[Interval(self.a+timedelta(seconds=2),self.b-timedelta(seconds=3))])
        self.assertEqual(r['aos']['bias_s'],-2)
        self.assertEqual(r['los']['bias_s'],3)
        self.assertEqual(r['aos']['rmse_s'],2)
        self.assertEqual(r['status'],'INSUFFICIENT_SAMPLE')

    def test_metrics_empty(self):
        self.assertIsNone(metrics([])['max_abs_s'])
        self.assertAlmostEqual(metrics([-3,4])['rmse_s'],(12.5)**.5)

    def test_large_error(self):
        r=self.compare_one([self.p],[Interval(self.a+timedelta(seconds=31),self.b)])
        self.assertEqual(r['status'],'FAIL')

    def test_exact_limit(self):
        r=self.compare_one([self.p],[Interval(self.a+timedelta(seconds=30),self.b)])
        self.assertEqual(r['status'],'INSUFFICIENT_SAMPLE')

    def test_missing_and_extra(self):
        r=self.compare_one([self.p],[Interval(self.b+timedelta(seconds=1),self.b+timedelta(minutes=1))])
        self.assertEqual((r['missed'],r['extra'],r['status']),(1,1,'FAIL'))

    def test_split_merge_ambiguous(self):
        r=self.compare_one([self.p],[Interval(self.a,self.a+timedelta(minutes=1)),Interval(self.a+timedelta(minutes=2),self.b)])
        self.assertEqual(r['ambiguous_rows'],3); self.assertEqual(r['matched'],0)
        self.assertEqual(r['status'],'FAIL')

    def test_clipped_endpoint(self):
        r=self.compare_one([Interval(START,self.b)],[Interval(START,self.b)])
        self.assertEqual(r['full_matched_passes'],0); self.assertEqual(r['aos']['count'],0)
        self.assertEqual(r['los']['count'],1)

    def test_boundary_disagreement(self):
        r=self.compare_one([Interval(START,self.b)],[Interval(START+timedelta(seconds=1),self.b)])
        self.assertEqual(r['boundary_mismatches'],1); self.assertEqual(r['status'],'FAIL')

    def test_no_pass_is_not_acceptance(self):
        r=self.compare_one([],[])
        self.assertEqual(r['matched'],0); self.assertNotIn('PASS',r['status'])

    def test_sample_gate_and_provider(self):
        m=make_manifest(synthetic_elements(10),STATION,START,END,kind='synthetic_fixture')
        windows={c['case_id']:[self.p,Interval(self.a+timedelta(hours=1),self.b+timedelta(hours=1))] for c in m['cases']}
        r,_=compare(m,windows,windows,'STK')
        self.assertEqual(r['full_matched_passes'],40); self.assertTrue(r['sample_requirement_met'])
        self.assertEqual(r['status'],'SYNTHETIC_COMPARISON_PASS')
        m['dataset_kind']='historical_tle'  # policy branch only, not a real dataset
        self.assertEqual(compare(m,windows,windows,'Orekit')[0]['status'],'PASS_ON_SUBMITTED_REFERENCE')
        self.assertEqual(compare(m,windows,windows,'SELF_CHECK')[0]['status'],'SELF_CHECK_OK')

    def test_manifest_roundtrip_and_missing_case(self):
        self.assertEqual(load_manifest(self.mp),self.m)
        self.m['cases'].clear(); write_json(self.mp,self.m)
        with self.assertRaises(ValueError): load_manifest(self.mp)

    def test_duplicate_tle(self):
        with self.assertRaises(ValueError): make_manifest([ISS,ISS],STATION,START,END)

    def test_expired_epoch(self):
        with self.assertRaises(ValueError): make_manifest([ISS],STATION,START+timedelta(days=30),END+timedelta(days=30))

    def test_invalid_mask(self):
        for masks in [(10,10),(90,),(-1,),(float('nan'),)]:
            with self.assertRaises(ValueError): make_manifest([ISS],STATION,START,END,masks)

    def test_csv_roundtrip_and_empty(self):
        for windows in [[self.p],[]]:
            write_windows(self.csv,{self.cid:windows})
            self.assertEqual(read_windows(self.csv,self.m),{self.cid:windows})

    def test_missing_case(self):
        write_windows(self.csv,{})
        with self.assertRaises(ValueError): read_windows(self.csv,self.m)

    def test_bad_csv(self):
        for row in [f'{self.cid},REPLACE,REPLACE', f'{self.cid},2014-01-23T01:00:00,2014-01-23T02:00:00',
                    f'{self.cid},2014-01-22T01:00:00Z,2014-01-23T02:00:00Z', 'wrong,,', f'{self.cid},,2014-01-23T02:00:00Z']:
            self.csv.write_text('case_id,start_utc,end_utc\n'+row+'\n')
            with self.assertRaises(ValueError): read_windows(self.csv,self.m)

    def test_duplicate_windows(self):
        write_windows(self.csv,{self.cid:[self.p,self.p]})
        with self.assertRaises(ValueError): read_windows(self.csv,self.m)

    def test_empty_mixed_with_windows(self):
        write_windows(self.csv,{self.cid:[self.p]})
        with self.csv.open('a') as f: f.write(self.cid+',,\n')
        with self.assertRaises(ValueError): read_windows(self.csv,self.m)

    def test_reference_hashes(self):
        write_windows(self.csv,{self.cid:[self.p]})
        seal(self.mp,self.csv,self.meta,'STK','test-only','fixture provenance')
        self.assertEqual(verify_seal(self.mp,self.csv,self.meta)['provider'],'STK')
        self.csv.write_text(self.csv.read_text()+'\n')
        with self.assertRaises(ValueError): verify_seal(self.mp,self.csv,self.meta)

    def test_manifest_hash_change(self):
        write_windows(self.csv,{self.cid:[self.p]})
        seal(self.mp,self.csv,self.meta,'Orekit','test-only','fixture provenance')
        self.mp.write_text(self.mp.read_text()+'\n')
        with self.assertRaises(ValueError): verify_seal(self.mp,self.csv,self.meta)

    def test_prepare_files(self):
        prepare(self.folder,[ISS],STATION,START,END,'historical_tle')
        m=load_manifest(self.mp); self.assertEqual(len(m['cases']),2)
        self.assertIn(ISS.line1,(self.folder/'orekit_cases.tsv').read_text())
        with self.assertRaises(ValueError): read_windows(self.folder/'reference_template.csv',m)

    def test_self_check(self):
        self_check(self.folder)
        r=read_json(self.folder/'self_check_report.json')
        self.assertEqual(r['status'],'SELF_CHECK_OK'); self.assertEqual(r['aos']['max_abs_s'],2)
        self.assertEqual(r['los']['max_abs_s'],3)

if __name__=='__main__': unittest.main()
