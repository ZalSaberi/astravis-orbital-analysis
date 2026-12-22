import csv
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from catalog import read_elements
from demo import ISS, START
from orbital_analysis import MeanElements, mean_elements, sample_times, GroundPoint, write_ground_track


class AnalysisTests(unittest.TestCase):
    def test_tle_elements(self):
        m=mean_elements(ISS)
        self.assertEqual((m.inclination_deg,m.raan_deg,m.eccentricity,m.arg_perigee_deg,m.mean_anomaly_deg),
                         (51.6498,109.4756,.0003572,55.9686,274.8005))
        self.assertEqual(m.mean_motion_rev_day,15.49815350)

    def test_omm_elements(self):
        p=Path(__file__).resolve().parents[1]/'samples'/'iss_historical.csv'
        self.assertEqual(mean_elements(read_elements(p)[0]),mean_elements(ISS))

    def test_period(self):
        self.assertAlmostEqual(mean_elements(ISS).period_s/60,92.9143,delta=.001)

    def test_circular_geometry(self):
        m=MeanElements(0,0,0,0,0,15)
        self.assertAlmostEqual(m.semi_major_axis_km,6945.03,delta=.1)
        self.assertAlmostEqual(m.perigee_proxy_km,m.apogee_proxy_km)

    def test_eccentric_geometry(self):
        m=MeanElements(90,1,.1,3,4,15)
        self.assertAlmostEqual(m.apogee_proxy_km-m.perigee_proxy_km,.2*m.semi_major_axis_km)

    def test_invalid_elements(self):
        for x in (0,-1,float('nan'),float('inf')):
            with self.subTest(x=x),self.assertRaises(ValueError):
                MeanElements(0,0,0,0,0,x)
        with self.assertRaises(ValueError): MeanElements(0,0,1,0,0,15)

    def test_sample_endpoints(self):
        end=START+timedelta(seconds=125)
        self.assertEqual(sample_times(START,end,60),[START,START+timedelta(seconds=60),START+timedelta(seconds=120),end])

    def test_exact_endpoint_no_duplicate(self):
        self.assertEqual(len(sample_times(START,START+timedelta(hours=2),60)),121)

    def test_invalid_sampling(self):
        for step in (0,-1,1.2,True):
            with self.subTest(step=step),self.assertRaises(ValueError): sample_times(START,START+timedelta(hours=1),step)
        with self.assertRaises(ValueError): sample_times(START,START+timedelta(days=8))
        with self.assertRaises(ValueError): sample_times(START,START+timedelta(days=1),1)
        with self.assertRaises(ValueError): sample_times(START,START)

    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as d:
            path=write_ground_track([GroundPoint(START,1,-2,400)],Path(d)/'a'/'track.csv')
            with path.open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['time_utc'],START.isoformat())
            self.assertEqual(float(rows[0]['height_wgs84_km']),400)
