import unittest
from datetime import timedelta
from core import Window, Pass
from batch import analyze_batch, covered_seconds, synthetic_elements
from demo import ISS, STATION, START, END


class FakeEngine:
    def __init__(self, element, station):
        self.element = element

    def find_passes(self, start, end, threshold):
        i = int(self.element.line1[2:7])-90000
        a = start+timedelta(seconds=i*10)
        b = a+timedelta(seconds=20)
        return [Pass(Window(a,b),a+timedelta(seconds=10),threshold+1)]


class BatchTests(unittest.TestCase):
    def test_fixture_unique(self):
        els=synthetic_elements(100)
        self.assertEqual(len({e.line1[2:7] for e in els}),100)
        self.assertTrue(all(e.name.startswith('SYNTHETIC-') for e in els))
        self.assertEqual(len({e.line2[17:25] for e in els}),100)

    def test_fixture_reproducible(self):
        self.assertEqual(synthetic_elements(50),synthetic_elements(50))

    def test_fixture_bounds(self):
        for n in (0,101):
            with self.assertRaises(ValueError): synthetic_elements(n)

    def test_union_overlap(self):
        def w(a,b): return Window(START+timedelta(seconds=a),START+timedelta(seconds=b))
        self.assertEqual(covered_seconds([w(10,30),w(0,20),w(12,15),w(50,60)],START,END),40)

    def test_union_boundary(self):
        self.assertEqual(covered_seconds([Window(START-timedelta(days=1),END+timedelta(days=1))],START,END),86400)

    def test_union_empty(self):
        self.assertEqual(covered_seconds([],START,END),0)

    def test_batch_counts_and_union(self):
        result=analyze_batch(synthetic_elements(50),STATION,START,END,engine_factory=FakeEngine)
        self.assertEqual(len(result.satellites),50)
        self.assertEqual(result.pass_count,50)
        self.assertEqual(result.covered_s,510)
        self.assertAlmostEqual(result.coverage_percent,510/86400*100)

    def test_batch_100(self):
        result=analyze_batch(synthetic_elements(100),STATION,ISS.epoch,ISS.epoch+timedelta(days=7),engine_factory=FakeEngine)
        self.assertEqual(result.pass_count,100)
        self.assertEqual(result.covered_s,1010)
        self.assertFalse(any(s.age_warning for s in result.satellites))

    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):
            analyze_batch([ISS,ISS],STATION,START,END,engine_factory=FakeEngine)

    def test_invalid_scenario(self):
        for start,end,threshold in [(END,START,10),(START,START+timedelta(days=8),10),(START,END,90),(START,END,float('nan'))]:
            with self.assertRaises(ValueError):
                analyze_batch([ISS],STATION,start,end,threshold,engine_factory=FakeEngine)

    def test_age_warning(self):
        start=ISS.epoch+timedelta(days=8)
        result=analyze_batch(synthetic_elements(1),STATION,start,start+timedelta(days=1),engine_factory=FakeEngine)
        self.assertTrue(result.satellites[0].age_warning)

    def test_failure_not_partial(self):
        class BrokenEngine(FakeEngine):
            def find_passes(self,*args): raise ValueError('bad orbit')
        with self.assertRaisesRegex(RuntimeError,'90000'):
            analyze_batch(synthetic_elements(2),STATION,START,END,engine_factory=BrokenEngine)
