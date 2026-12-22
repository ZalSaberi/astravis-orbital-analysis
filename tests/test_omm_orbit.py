"""Integration checks; require the installed Skyfield dependency."""
import unittest
from datetime import timedelta
from catalog import OMM
from core import OrbitEngine
from demo import ISS, STATION, START, END
from test_catalog import FIELDS


class OMMOrbitTests(unittest.TestCase):
    def test_equivalent_geometry(self):
        a=OrbitEngine(ISS,STATION); b=OrbitEngine.from_omm(OMM(FIELDS),STATION)
        for h in (0,6,12,23):
            t=START+timedelta(hours=h); x=a.look(t); y=b.look(t)
            self.assertAlmostEqual(x.elevation_deg,y.elevation_deg,delta=.02)
            self.assertAlmostEqual(x.range_km,y.range_km,delta=.3)
            self.assertLessEqual(abs((x.azimuth_deg-y.azimuth_deg+180)%360-180),.02)

    def test_equivalent_passes(self):
        a=OrbitEngine(ISS,STATION).find_passes(START,END,30)
        b=OrbitEngine.from_omm(OMM(FIELDS),STATION).find_passes(START,END,30)
        self.assertEqual(len(a),2); self.assertEqual(len(b),2)
        for x,y in zip(a,b):
            self.assertAlmostEqual((x.window.start-y.window.start).total_seconds(),0,delta=3)
            self.assertAlmostEqual((x.window.end-y.window.end).total_seconds(),0,delta=3)
