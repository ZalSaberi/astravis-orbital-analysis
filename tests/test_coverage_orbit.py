import unittest
from datetime import timedelta
from batch import analyze_batch,synthetic_elements
from coverage_analysis import from_batch,compare_sites,polygon_grid,analyze_region
from demo import ISS,STATION,START,END
from core import Station

class CoverageOrbitTests(unittest.TestCase):
    def test_historical_coverage(self):
        c=from_batch(analyze_batch([ISS],STATION,START,END,30),START,END)
        self.assertEqual(c.pass_count,2);self.assertAlmostEqual(c.covered_s,344.6,delta=2)
        self.assertEqual(c.max_visible,1);self.assertEqual(c.at_least_percent(2),0)
    def test_site_regression(self):
        start=ISS.epoch;end=start+timedelta(days=1)
        els=synthetic_elements(5)
        s=compare_sites(els,{'A':STATION,'B':Station(0,0)},start,end)
        for site in s:
            b=analyze_batch(els,site.station,start,end)
            self.assertAlmostEqual(site.coverage.coverage_percent,b.coverage_percent)
    def test_region_bounds(self):
        start=ISS.epoch;end=start+timedelta(days=1)
        pts=polygon_grid([(0,0),(0,2),(2,2),(2,0)],2,2)
        r=analyze_region(synthetic_elements(3),pts,start,end)
        self.assertLessEqual(r.all_samples_percent,min(s.coverage.coverage_percent for s in r.sites)+1e-8)
        self.assertGreaterEqual(r.weighted_mean_percent,min(s.coverage.coverage_percent for s in r.sites)-1e-8)
        self.assertLessEqual(r.weighted_mean_percent,max(s.coverage.coverage_percent for s in r.sites)+1e-8)
