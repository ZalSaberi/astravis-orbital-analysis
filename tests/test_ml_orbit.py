import unittest
from ml_engine import make_cases, simulate, generate, evaluate
from sensitivity import Scenario, fictional_elements
from ml_engine import START, END, PLANES
from demo import STATION
from core import Station
from batch import analyze_batch


class MLOrbitTests(unittest.TestCase):
    def test_label_matches_deterministic_engine(self):
        c=make_cases(4)[0]
        s=Scenario(c.altitude_km,c.inclination_deg,c.count,PLANES,c.phase_fraction,c.mask_deg)
        b=analyze_batch(fictional_elements(s,START),Station(c.latitude_deg,STATION.longitude_deg,STATION.height_m),START,END,c.mask_deg)
        self.assertAlmostEqual(simulate(c).coverage_percent,b.coverage_percent,places=9)
    def test_small_physics_pipeline(self):
        samples=generate(4); self.assertEqual(len(samples),12)
        report,rows=evaluate(samples)
        self.assertEqual(report['status'],'SMOKE_ONLY'); self.assertEqual(len(rows),3)
