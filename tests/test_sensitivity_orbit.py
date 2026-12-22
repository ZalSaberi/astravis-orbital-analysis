import unittest
from datetime import timedelta
from demo import ISS, STATION
from batch import analyze_batch
from sensitivity import Scenario, fictional_elements, run_experiment
from coverage_analysis import from_batch

START=ISS.epoch
END=START+timedelta(hours=6)

class SensitivityOrbitTests(unittest.TestCase):
    def test_baseline_matches_batch(self):
        base=Scenario();r=run_experiment(STATION,START,END,base,{'mask_deg':[20]})
        c=from_batch(analyze_batch(fictional_elements(base,START),STATION,START,END,base.mask_deg),START,END)
        self.assertAlmostEqual(r[0].coverage_percent,c.coverage_percent,places=9)
        self.assertEqual(r[0].pass_count,c.pass_count)
        self.assertAlmostEqual(r[0].max_gap_s,c.max_gap_s,places=6)
    def test_mask_monotonic(self):
        r=run_experiment(STATION,START,END,levels={'mask_deg':[5,20]})
        self.assertGreaterEqual(r[1].coverage_percent+1e-5,r[0].coverage_percent)
        self.assertGreaterEqual(r[0].coverage_percent+1e-5,r[2].coverage_percent)
        self.assertGreaterEqual(r[2].max_gap_s+1e-3,r[0].max_gap_s)
    def test_full_experiment_bounds(self):
        r=run_experiment(STATION,START,END)
        self.assertEqual(len(r),11)
        for o in r:
            self.assertTrue(0<=o.at_least_two_percent<=o.coverage_percent+1e-8<=100+1e-8)
            self.assertTrue(0<=o.max_gap_s<=21600)
            self.assertTrue(0<=o.mean_visible<=o.scenario.count+1e-8)
