import unittest
from datetime import datetime, timedelta, timezone
from core import TLE, Station, as_utc, pair_events
from demo import ISS, START, END


def at(seconds):
    return START + timedelta(seconds=seconds)


class CoreTests(unittest.TestCase):
    def test_epoch(self):
        expected = datetime(2014, 1, 20, 22, 23, 4, tzinfo=timezone.utc)
        self.assertAlmostEqual((ISS.epoch - expected).total_seconds(), 0, places=2)

    def test_checksum_rejects_bad_line(self):
        bad = ISS.line1[:-1] + str((int(ISS.line1[-1]) + 1) % 10)
        with self.assertRaisesRegex(ValueError, 'Checksum'):
            TLE('bad', bad, ISS.line2)

    def test_bad_line_length(self):
        with self.assertRaises(ValueError):
            TLE('bad', ISS.line1[:-1], ISS.line2)

    def test_station_range(self):
        for coords in [(91, 0), (0, 181), (float('nan'), 0)]:
            with self.subTest(coords=coords), self.assertRaises(ValueError):
                Station(*coords)

    def test_timezone_required(self):
        with self.assertRaises(ValueError):
            as_utc(datetime(2014, 1, 23))

    def test_timezone_conversion(self):
        zone = timezone(timedelta(hours=3, minutes=30))
        self.assertEqual(as_utc(START.astimezone(zone)), START)

    def test_normal_pass_multiple_peaks(self):
        windows = pair_events(START, END, [(at(10), 0), (at(15), 1),
                              (at(20), 1), (at(30), 2)], False)
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0].duration_s, 20)

    def test_no_pass(self):
        self.assertEqual(pair_events(START, END, [], False), [])

    def test_full_visibility(self):
        w, = pair_events(START, END, [], True)
        self.assertTrue(w.clipped_start and w.clipped_end)
        self.assertEqual(w.duration_s, 86400)

    def test_clipped_start(self):
        w, = pair_events(START, END, [(at(10), 2)], True)
        self.assertTrue(w.clipped_start)
        self.assertFalse(w.clipped_end)
        self.assertEqual(w.duration_s, 10)

    def test_clipped_end(self):
        w, = pair_events(START, END, [(END - timedelta(seconds=20), 0)], False)
        self.assertFalse(w.clipped_start)
        self.assertTrue(w.clipped_end)
        self.assertEqual(w.duration_s, 20)

    def test_zero_duration(self):
        self.assertEqual(pair_events(START, END, [(END, 0)], False), [])

    def test_invalid_event_sequence(self):
        with self.assertRaises(ValueError):
            pair_events(START, END, [(at(10), 2)], False)

    def test_invalid_time_interval(self):
        with self.assertRaises(ValueError):
            pair_events(END, START, [], False)


if __name__ == '__main__':
    unittest.main()
