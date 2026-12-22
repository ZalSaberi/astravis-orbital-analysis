import unittest
from datetime import timedelta
from core import OrbitEngine
from batch import analyze_batch, synthetic_elements
from catalog import OMM
from demo import ISS, STATION, START, END
from test_catalog import FIELDS


class BatchOrbitTests(unittest.TestCase):
    def test_historical_regression(self):
        result=analyze_batch([ISS],STATION,START,END,30)
        single=OrbitEngine(ISS,STATION).find_passes(START,END,30)
        self.assertEqual(result.satellites[0].passes,tuple(single))
        self.assertEqual(result.pass_count,2)
        self.assertAlmostEqual(result.covered_s,sum(x.window.duration_s for x in single))

    def test_mixed_formats(self):
        fields=dict(FIELDS); fields['NORAD_CAT_ID']='90001'; fields['OBJECT_NAME']='SYNTHETIC TEST'
        result=analyze_batch([ISS,OMM(fields)],STATION,START,END,30)
        self.assertEqual(result.pass_count,4)
        # Same orbital elements in different formats; coverage not doubled.
        self.assertAlmostEqual(result.covered_s,sum(p.window.duration_s for p in result.satellites[0].passes),delta=6)

    def test_synthetic_batch(self):
        els=synthetic_elements(5); start=ISS.epoch; end=start+timedelta(days=1)
        result=analyze_batch(els,STATION,start,end,10)
        self.assertEqual(len(result.satellites),5)
        self.assertGreater(result.pass_count,0)
        self.assertLessEqual(result.coverage_percent,100)
        for el,r in zip(els,result.satellites):
            expected=OrbitEngine(el,STATION).find_passes(start,end,10)
            self.assertEqual(r.passes,tuple(expected))
