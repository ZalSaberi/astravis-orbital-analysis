"""Requires Skyfield. Reference: official Skyfield historical ISS example."""
import unittest
from datetime import datetime, timedelta, timezone
from core import OrbitEngine
from demo import ISS, STATION, START, END


class OrbitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = OrbitEngine(ISS, STATION)

    def test_documented_look_angles(self):
        t = datetime(2014, 1, 23, 11, 18, 7, tzinfo=timezone.utc)
        p = self.engine.look(t)
        self.assertAlmostEqual(p.elevation_deg, 16 + 16/60 + 32.6/3600, delta=0.02)
        self.assertAlmostEqual(p.azimuth_deg, 350 + 15/60 + 20.4/3600, delta=0.02)
        self.assertAlmostEqual(p.range_km, 1168.7, delta=0.3)

    def test_documented_passes(self):
        passes = self.engine.find_passes(START, END, 30)
        self.assertEqual(len(passes), 2)
        expected = [('06:25:37', '06:26:58', '06:28:19'),
                    ('12:54:56', '12:56:27', '12:57:58')]
        for p, times in zip(passes, expected):
            for actual, ref in zip((p.window.start, p.peak_time, p.window.end), times):
                h, m, s = map(int, ref.split(':'))
                reference = START + timedelta(hours=h, minutes=m, seconds=s)
                self.assertAlmostEqual((actual-reference).total_seconds(), 0, delta=3)
            self.assertGreaterEqual(p.peak_elevation_deg, 30)
            self.assertGreater(p.window.duration_s, 0)

    def test_clipped_both_ends(self):
        start = START + timedelta(hours=6, minutes=26)
        end = start + timedelta(seconds=60)
        p, = self.engine.find_passes(start, end, 30)
        self.assertTrue(p.window.clipped_start and p.window.clipped_end)
        self.assertEqual(p.window.duration_s, 60)

    def test_no_pass(self):
        self.assertEqual(self.engine.find_passes(START, START + timedelta(minutes=1), 30), [])

    def test_invalid_threshold(self):
        with self.assertRaises(ValueError):
            self.engine.find_passes(START, END, 90)


if __name__ == '__main__':
    unittest.main()
