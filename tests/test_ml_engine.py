import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from ml_engine import (Case, Sample, MASKS, FEATURES, make_cases, simulate, generate,
                       validate_samples, write_dataset, read_dataset, metrics, evaluate, write_evaluation)


def mock_label(case):
    # Deliberately artificial function for software tests ONLY, never a physics result.
    return Sample(case, 30 + .02*(case.altitude_km-450) + case.count - case.mask_deg)


class MLTests(unittest.TestCase):
    def test_design_size(self):
        cases=make_cases(); self.assertEqual(len(cases),300)
        self.assertEqual(len({c.group for c in cases}),100)
    def test_reproducibility(self):
        self.assertEqual(make_cases(4),make_cases(4)); self.assertNotEqual(make_cases(4,1),make_cases(4,2))
    def test_feature_order(self):
        c=make_cases(4)[0]; self.assertEqual(c.features(),[getattr(c,k) for k in FEATURES]); self.assertEqual(len(FEATURES),6)
    def test_domain(self):
        c=make_cases(4)[0]
        for kw in ({'altitude_km':400},{'latitude_deg':float('nan')},{'count':7},{'mask_deg':15},{'phase_fraction':1.1}):
            with self.assertRaises(ValueError): replace(c,**kw)
    def test_invalid_group_count(self):
        for n in (3,101,4.0):
            with self.assertRaises(ValueError): make_cases(n)
    def test_group_integrity(self):
        s=generate(4,simulator=mock_label)
        with self.assertRaises(ValueError): validate_samples(s[:-1])
        with self.assertRaises(ValueError): validate_samples(s+(s[0],))
        with self.assertRaises(ValueError): validate_samples(s+tuple(Sample(replace(x.case,group=4),x.coverage_percent) for x in s[:3]))
    def test_monotonic_label(self):
        s=list(generate(4,simulator=mock_label)); s[2]=Sample(s[2].case,99.)
        with self.assertRaises(ValueError): validate_samples(s)
    def test_bad_label(self):
        for v in (-1,101,float('nan')):
            with self.assertRaises(ValueError): Sample(make_cases(4)[0],v)
    def test_incomplete_batch(self):
        with self.assertRaises(ValueError): simulate(make_cases(4)[0],batch_runner=lambda *a:SimpleNamespace(satellites=[],coverage_percent=20))
    def test_stale_batch(self):
        c=make_cases(4)[0]
        with self.assertRaises(ValueError): simulate(c,batch_runner=lambda *a:SimpleNamespace(satellites=[SimpleNamespace(age_warning=True)]*c.count,coverage_percent=20))
    def test_simulation_contract(self):
        c=make_cases(4)[0]
        def runner(elements,station,start,end,mask):
            self.assertEqual(len(elements),c.count); self.assertEqual(station.latitude_deg,c.latitude_deg)
            self.assertEqual((end-start).total_seconds(),86400); self.assertEqual(mask,c.mask_deg)
            return SimpleNamespace(satellites=[SimpleNamespace(age_warning=False)]*c.count,coverage_percent=20)
        self.assertEqual(simulate(c,batch_runner=runner),Sample(c,20))
    def test_roundtrip(self):
        s=generate(4,simulator=mock_label)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'data.csv'; write_dataset(p,s); actual,meta=read_dataset(p)
            self.assertEqual(actual,s); self.assertEqual(meta['rows'],12)
            p.write_text(p.read_text()+'\n')
            with self.assertRaises(ValueError): read_dataset(p)
    def test_seed_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): write_dataset(Path(d)/'a.csv',generate(4,1,simulator=mock_label))
    def test_metrics(self):
        m=metrics([0,2],[0,0]); self.assertEqual(m['mae_pp'],1); self.assertAlmostEqual(m['rmse_pp'],2**.5); self.assertEqual(m['r2'],-1)
        self.assertIsNone(metrics([2,2],[2,2])['r2'])
    def test_split_and_predictions(self):
        s=generate(12,simulator=mock_label); report,rows=evaluate(s)
        self.assertEqual(report['status'],'SMOKE_ONLY'); self.assertEqual(report['test_rows'],9)
        self.assertFalse(set(report['train_groups'])&set(report['test_groups']))
        self.assertEqual(len(rows),report['test_rows'])
        for row in rows:
            for k in ('mean','linear','random_forest'):
                self.assertTrue(0<=row[k+'_prediction_percent']<=100)
        r2,rows2=evaluate(s); self.assertEqual(rows,rows2)
    def test_report_export(self):
        report,rows=evaluate(generate(4,simulator=mock_label))
        with tempfile.TemporaryDirectory() as d:
            write_evaluation(d,report,rows)
            self.assertEqual(json.loads((Path(d)/'metrics.json').read_text())['status'],'SMOKE_ONLY')
            self.assertTrue((Path(d)/'predictions.csv').is_file())
    def test_full_experiment_status(self):
        r,rows=evaluate(generate(100,simulator=mock_label))
        self.assertEqual((r['train_rows'],r['test_rows']),(240,60)); self.assertEqual(len(rows),60)
        self.assertIn(r['status'],('EXPERIMENTAL_RF_BETTER','EXPERIMENTAL_RF_NOT_BETTER'))
        self.assertFalse(r['formal_acceptance'])
