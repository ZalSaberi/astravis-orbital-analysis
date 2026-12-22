"""Regression tests for the Skyfield-to-UTC boundary adapter; no Skyfield needed."""
import unittest
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock
from core import (EVENT_BOUNDARY_TOLERANCE, LookAngle, OrbitEngine,
                  normalize_search_events, pair_events)
from demo import ISS, START, END


class EventBoundaryTests(unittest.TestCase):
    def test_microseconds_before_start(self):
        with self.assertWarnsRegex(RuntimeWarning, 'boundary normalized'):
            result = normalize_search_events(START, END, [(START-timedelta(microseconds=40), 0)])
        self.assertEqual(result, [(START, 0)])

    def test_microseconds_after_end(self):
        with self.assertWarnsRegex(RuntimeWarning, 'boundary normalized'):
            result = normalize_search_events(START, END, [(END+timedelta(microseconds=40), 2)])
        self.assertEqual(result, [(END, 2)])

    def test_exact_tolerance_and_interior_unchanged(self):
        event = (START+timedelta(seconds=5), 1)
        with self.assertWarns(RuntimeWarning):
            result = normalize_search_events(START, END, [(START-EVENT_BOUNDARY_TOLERANCE, 0), event])
        self.assertEqual(result, [(START, 0), event])

    def test_larger_offsets_rejected_with_diagnostics(self):
        for t in (START-timedelta(milliseconds=2), END+timedelta(seconds=1)):
            with self.subTest(t=t), self.assertRaisesRegex(ValueError, 'offset_s='):
                normalize_search_events(START, END, [(t, 0)])

    def test_pair_events_stays_strict(self):
        with self.assertRaisesRegex(ValueError, 'outside analysis interval'):
            pair_events(START, END, [(END+timedelta(microseconds=1), 2)], True)

    def test_invalid_event_not_silently_removed(self):
        with self.assertRaisesRegex(ValueError, 'Unknown event code'):
            normalize_search_events(START, END, [(START, 9)])

    def test_find_passes_uses_normalized_events(self):
        # Exercise the actual engine adapter, including clipped window/peak
        # processing, with a mock Skyfield event stream at the end boundary.
        engine = OrbitEngine.__new__(OrbitEngine)
        engine.tle = ISS
        engine.station = object()
        engine.ts = SimpleNamespace(from_datetime=lambda t: t)
        engine.satellite = Mock()
        start = START
        end = start+timedelta(seconds=60)
        times = [start+timedelta(seconds=10), start+timedelta(seconds=30),
                 end+timedelta(microseconds=40)]
        engine.satellite.find_events.return_value = (
            [SimpleNamespace(utc_datetime=lambda t=t: t) for t in times], [0, 1, 2])
        engine.look = lambda t: LookAngle(45.0 if t == times[1] else (0.0 if t == start else 10.0), 0.0, 1000.0)
        with self.assertWarnsRegex(RuntimeWarning, 'boundary normalized'):
            p, = engine.find_passes(start, end, 10.0)
        self.assertEqual(p.window.start, times[0])
        self.assertEqual(p.window.end, end)
        self.assertEqual(p.window.duration_s, 50.0)
        self.assertEqual(p.peak_time, times[1])
        self.assertFalse(p.window.clipped_end)
