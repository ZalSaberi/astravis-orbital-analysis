"""Skyfield integration: historical documentation + physical invariants."""
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from demo import ISS
from catalog import read_elements
from orbital_analysis import OrbitalAnalysis

T=datetime(2014,1,23,11,18,7,tzinfo=timezone.utc)


class AnalysisOrbitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.a=OrbitalAnalysis(ISS)

    def test_documented_position(self):
        s=self.a.state(T)
        for got,want in zip(s.position_km,(-3918.87650458,-1887.64838745,5209.08801512)):
            self.assertAlmostEqual(got,want,delta=.3)
        self.assertTrue(7 < s.speed_km_s < 8.5)

    def test_documented_geographic_position(self):
        p=self.a.ground_track(T,T+timedelta(seconds=1),1)[0]
        self.assertAlmostEqual(p.latitude_deg,50+14/60+37.4/3600,delta=.01)
        self.assertAlmostEqual(p.longitude_deg,-(86+23/60+23.3/3600),delta=.01)
        self.assertTrue(350 < p.height_km < 500)

    def test_frame_radius_invariant(self):
        a=self.a.state(T,'GCRS')
        for frame in ('ITRS','TEME'):
            b=self.a.state(T,frame)
            self.assertEqual(b.frame,frame)
            self.assertAlmostEqual(a.radius_km,b.radius_km,delta=.001)
        with self.assertRaises(ValueError): self.a.state(T,'UNKNOWN')

    def test_velocity_finite_difference(self):
        # Compare velocity with the numerical derivative in the same frame.
        for frame in ('GCRS','ITRS'):
            a=self.a.state(T-timedelta(seconds=1),frame)
            b=self.a.state(T+timedelta(seconds=1),frame)
            v=self.a.state(T,frame).velocity_km_s
            for x,y,z in zip(a.position_km,b.position_km,v):
                self.assertAlmostEqual((y-x)/2,z,delta=.01)

    def test_track_endpoints(self):
        end=T+timedelta(hours=2)
        points=self.a.ground_track(T,end,60)
        self.assertEqual(len(points),121)
        self.assertEqual((points[0].time,points[-1].time),(T,end))
        self.assertTrue(all(-90<=p.latitude_deg<=90 and -180<=p.longitude_deg<=180 for p in points))

    def test_omm_state(self):
        p=Path(__file__).resolve().parents[1]/'samples'/'iss_historical.csv'
        other=OrbitalAnalysis(read_elements(p)[0])
        for x,y in zip(self.a.state(T).position_km,other.state(T).position_km):
            self.assertAlmostEqual(x,y,delta=.3)
