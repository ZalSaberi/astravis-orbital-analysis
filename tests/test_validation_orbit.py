import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from demo import ISS, STATION, START, END
from validation_demo import prepare, compute
from validation import load_manifest, read_windows, compare, Interval, utc
from core import OrbitEngine

class ValidationOrbitTests(unittest.TestCase):
    def test_prepare_compute_and_documented_passes(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp); prepare(folder,[ISS],STATION,START,END,'historical_tle')
            compute(folder); m=load_manifest(folder/'manifest.json')
            actual=read_windows(folder/'astravis.csv',m)
            windows=actual['25544-M02']; self.assertEqual(len(windows),2)
            expected=[Interval(utc('2014-01-23T06:25:37Z'),utc('2014-01-23T06:28:19Z')),
                      Interval(utc('2014-01-23T12:54:56Z'),utc('2014-01-23T12:57:58Z'))]
            # Skyfield documentation regression, not an independent reference.
            for a,b in zip(windows,expected):
                self.assertLessEqual(abs((a.start-b.start).total_seconds()),3)
                self.assertLessEqual(abs((a.end-b.end).total_seconds()),3)
            for c in m['cases']:
                standalone=OrbitEngine(ISS,STATION).find_passes(START,END,c['mask_deg'])
                self.assertEqual(actual[c['case_id']],[Interval(p.window.start,p.window.end) for p in standalone])
            self.assertEqual(compare(m,actual,actual,'SELF_CHECK')[0]['status'],'SELF_CHECK_OK')

if __name__=='__main__': unittest.main()
