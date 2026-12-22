import unittest
from datetime import timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from core import Window, Station
from batch import analyze_batch, synthetic_elements
from demo import START, STATION
from coverage_analysis import (summarize,from_batch,polygon_grid,compare_sites,analyze_region,
                               summarize_region,SiteResult)
from coverage_demo import write_heatmap, write_csv
from test_batch import FakeEngine

END=START+timedelta(seconds=100)
def w(a,b): return Window(START+timedelta(seconds=a),START+timedelta(seconds=b))
def summary(mapping): return summarize(mapping,START,END)
def runner(elements,station,start,end,threshold):
    return analyze_batch(elements,station,start,end,threshold,engine_factory=FakeEngine)

class CoverageTests(unittest.TestCase):
    def test_overlap(self):
        c=summary({1:[w(10,40)],2:[w(30,60)]})
        self.assertEqual(c.covered_s,50); self.assertEqual(c.at_least_percent(2),10)
        self.assertEqual(c.max_visible,2); self.assertEqual(c.mean_visible,.6)
        self.assertEqual(c.max_gap_s,40);self.assertEqual(c.mean_gap_s,25)
        self.assertEqual(c.first_access_wait_s,10);self.assertEqual(c.mean_pass_s,30)
    def test_touching(self):
        c=summary({1:[w(0,40)],2:[w(40,100)]})
        self.assertEqual(c.coverage_percent,100);self.assertEqual(c.max_visible,1)
        self.assertEqual(c.gaps,());self.assertEqual(len(c.timeline),1)
    def test_same_satellite_not_double(self):
        c=summary({1:[w(0,30),w(20,50),w(10,15)]})
        self.assertEqual(c.covered_s,50);self.assertEqual(c.max_visible,1)
    def test_empty(self):
        c=summary({});self.assertEqual(c.covered_s,0);self.assertEqual(c.max_gap_s,100)
        self.assertIsNone(c.first_access_wait_s);self.assertEqual(c.mean_pass_s,0)
    def test_full(self):
        c=summary({1:[w(-20,110)]});self.assertEqual(c.covered_s,100)
        self.assertEqual(c.first_access_wait_s,0);self.assertEqual(c.max_gap_s,0)
    def test_outside_and_zero(self):
        c=summary({1:[w(-20,-1),w(100,120),w(20,20)]})
        self.assertEqual(c.pass_count,0)
    def test_reversed(self):
        with self.assertRaises(ValueError): summary({1:[w(20,10)]})
    def test_duration_balance(self):
        c=summary({1:[w(2,7),w(16,18)],2:[w(3,9)]})
        self.assertEqual(c.covered_s+sum(x.duration_s for x in c.gaps),100)
        self.assertEqual(sum(x.duration_s for x in c.timeline),100)
    def test_bad_count(self):
        with self.assertRaises(ValueError): summary({}).at_least_percent(0)
    def test_batch_consistency(self):
        b=runner(synthetic_elements(3),STATION,START,END,10)
        self.assertEqual(from_batch(b,START,END).covered_s,40)
    def test_sites(self):
        s=compare_sites(synthetic_elements(2),{'A':STATION,'B':Station(0,0)},START,END,batch_runner=runner)
        self.assertEqual([x.name for x in s],['A','B']);self.assertEqual(s[0].coverage.covered_s,30)

class RegionTests(unittest.TestCase):
    def test_grid(self):
        pts=polygon_grid([(0,0),(0,2),(2,2),(2,0)],2,2)
        self.assertEqual(len(pts),4);self.assertGreater(pts[0].weight,pts[2].weight)
        self.assertEqual(pts[0].station,Station(.5,.5))
    def test_triangle(self):
        pts=polygon_grid([(0,0),(0,2),(2,0)],4,4)
        self.assertEqual(len(pts),10)
    def test_invalid_polygon(self):
        for poly in [[(0,0),(2,2),(0,2),(2,0)],[(0,0),(1,1),(2,2)],[(0,179),(0,-179),(1,179)]]:
            with self.assertRaises(ValueError): polygon_grid(poly)
    def test_grid_limit(self):
        with self.assertRaises(ValueError): polygon_grid([(0,0),(0,1),(1,1)],11,10)
    def test_mean_not_simultaneous(self):
        pts=polygon_grid([(0,0),(0,2),(1,2),(1,0)],1,2)
        sites=[SiteResult('A',pts[0].station,summary({1:[w(0,50)]}),0),
               SiteResult('B',pts[1].station,summary({1:[w(50,100)]}),0)]
        r=summarize_region(pts,sites,START,END)
        self.assertAlmostEqual(r.weighted_mean_percent,50);self.assertEqual(r.all_samples_percent,0)
    def test_region_runner(self):
        pts=polygon_grid([(0,0),(0,2),(1,2),(1,0)],1,2)
        r=analyze_region(synthetic_elements(2),pts,START,END,batch_runner=runner)
        self.assertAlmostEqual(r.weighted_mean_percent,30);self.assertEqual(r.all_samples_percent,30)
        with TemporaryDirectory() as d:
            path=Path(d)/'map.svg';write_heatmap(path,r)
            import xml.etree.ElementTree as ET
            self.assertTrue(ET.parse(path).getroot().tag.endswith('svg'))
    def test_csv_export(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'x.csv';write_csv(path,[{'a':1,'b':2}]);self.assertEqual(path.read_text().splitlines(),['a,b','1,2'])
