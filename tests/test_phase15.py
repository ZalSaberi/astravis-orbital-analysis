import tempfile
import unittest
from pathlib import Path
from datetime import timedelta
from dataclasses import replace
from core import TLE, Station, tle_checksum
from demo import ISS
from batch import synthetic_elements
from phase15 import choose, prepare, verify, leo, audit
from validation import read_json,write_json

# Artificial test-only records. Never packaged as a reference dataset.
def sample_records(n=50):
    records=[]
    for i in range(n):
        ident=f'{10000+i:05d}'; a=ISS.line1[:2]+ident+ISS.line1[7:68]; b=ISS.line2[:2]+ident+ISS.line2[7:68]
        records.append(TLE(f'TEST-ONLY-{i}',a+str(tle_checksum(a)),b+str(tle_checksum(b))))
    return records

class Phase15Tests(unittest.TestCase):
    def test_synthetic_rejected(self):
        self.assertTrue(all(not leo(e) for e in synthetic_elements(50)))
        with self.assertRaises(ValueError): choose(synthetic_elements(50))
    def test_insufficient(self):
        with self.assertRaisesRegex(ValueError,'49 eligible'): choose(sample_records(49))
    def test_selection_deterministic(self):
        records=sample_records(51); a,start,end=choose(records[::-1]+[records[0]])
        self.assertEqual(a,records[:50]); self.assertEqual(end-start,timedelta(days=1))
    def test_old_records_rejected(self):
        with self.assertRaises(ValueError): choose(sample_records(),ISS.epoch+timedelta(days=4))
    def test_future_epoch_rejected(self):
        with self.assertRaises(ValueError): choose(sample_records(),ISS.epoch-timedelta(hours=1))
    def test_iss_only_cannot_pass(self):
        self.assertTrue(leo(ISS)); self.assertRaises(ValueError,choose,[ISS])
    def make(self,d):
        f=Path(d)/'input.tle'; f.write_text(''.join(f'{e.name}\n{e.line1}\n{e.line2}\n' for e in sample_records()))
        folder=Path(d)/'frozen'; prepare(f,folder,'https://example.invalid/test-only',ISS.epoch,None,Station(0,0)); return folder,f
    def test_freeze_and_verify(self):
        with tempfile.TemporaryDirectory() as d:
            folder,f=self.make(d); m,els,p=verify(folder)
            self.assertEqual(len(m['cases']),100); self.assertEqual(len(els),50)
            self.assertEqual((folder/'source.tle').read_bytes(),f.read_bytes())
    def test_mutated_source_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder,f=self.make(d); (folder/'source.tle').write_text('changed')
            with self.assertRaisesRegex(ValueError,'changed'): verify(folder)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            folder,f=self.make(d)
            with self.assertRaisesRegex(ValueError,'never overwritten'): prepare(f,folder,'https://example.invalid/test-only',ISS.epoch,None,Station(0,0))
    def test_missing_references_never_ready(self):
        with tempfile.TemporaryDirectory() as d:
            folder,f=self.make(d); audit(folder); r=read_json(folder/'phase15_acceptance.json')
            self.assertEqual(r['status'],'EVIDENCE_INCOMPLETE'); self.assertFalse(r['formal_acceptance'])
            self.assertEqual(r['references']['STK']['status'],'MISSING'); self.assertEqual(r['references']['Orekit']['status'],'MISSING')
    def test_mismatched_benchmark_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder,f=self.make(d); write_json(folder/'benchmark.json',{'dataset_sha256':'bad'}); audit(folder)
            self.assertEqual(read_json(folder/'phase15_acceptance.json')['benchmark']['status'],'INVALID')

    def test_mutated_orekit_cases_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            folder,f=self.make(d); (folder/'orekit_cases.tsv').write_text('changed')
            with self.assertRaisesRegex(ValueError,'changed'): verify(folder)

    def test_omm_export_roundtrip_if_sgp4_present(self):
        try: import sgp4
        except ImportError: self.skipTest('sgp4 not installed')
        from catalog import read_elements
        from phase15 import to_tle
        e=read_elements(Path(__file__).resolve().parents[1]/'samples/iss_historical.csv')[0]
        tle=to_tle(e)
        self.assertEqual(int(tle.line1[2:7]),25544)
        self.assertLessEqual(abs(tle.epoch-e.epoch).total_seconds(),.001)
