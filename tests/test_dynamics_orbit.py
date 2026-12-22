import unittest
from datetime import datetime,timedelta,timezone
import numpy as np
from demo import ISS
from orbital_analysis import OrbitalAnalysis
from dynamics import compare_models,compare_states,ground_points

T=datetime(2014,1,23,11,18,7,tzinfo=timezone.utc)

class DynamicsOrbitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=OrbitalAnalysis(ISS)
        cls.series=compare_models(cls.a,T,T+timedelta(hours=2),120)

    def test_common_initial_state(self):
        ref=self.series['sgp4']
        for name in ('two_body','j2'):
            s=self.series[name]
            self.assertEqual(len(s),61)
            self.assertEqual(s[0],ref[0])
            self.assertEqual(s[-1].time,ref[-1].time)

    def test_finite_model_differences(self):
        for name in ('two_body','j2'):
            d=compare_states(self.series['sgp4'],self.series[name])
            self.assertTrue(np.isfinite([x[1:] for x in d]).all())
            self.assertEqual(d[0][1:],(0.,0.))
            self.assertGreater(d[-1][1],0.)

    def test_ground_track_conversion(self):
        points=ground_points(self.series['sgp4'],self.a.ts)
        original=self.a.ground_track(T,T+timedelta(hours=2),120)
        for a,b in zip(points,original):
            self.assertAlmostEqual(a.latitude_deg,b.latitude_deg,delta=1e-6)
            self.assertAlmostEqual(a.longitude_deg,b.longitude_deg,delta=1e-6)
            self.assertAlmostEqual(a.height_km,b.height_km,delta=1e-5)
        for name in ('two_body','j2'):
            p=ground_points(self.series[name],self.a.ts)
            self.assertEqual(len(p),61)
            self.assertTrue(all(-90<=x.latitude_deg<=90 and -180<=x.longitude_deg<=180 and x.height_km>0 for x in p))
