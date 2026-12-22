"""Replay the portion of the seeded ML run reported to fail (requires Skyfield)."""
import unittest
from ml_engine import make_cases, simulate


class MLBoundaryOrbitTests(unittest.TestCase):
    def test_replay_reported_failure_range(self):
        # Progress was printed every 30 cases; the error followed 150/300.
        # The reported fixture ID 90015 occurs only in the 18-member cases.
        # Replay all 30 cases, not just the suspected ID or one threshold.
        cases = make_cases()[150:180]
        results = []
        for index, case in enumerate(cases, 151):
            with self.subTest(case_number=index, group=case.group, mask=case.mask_deg):
                value = simulate(case).coverage_percent
                self.assertGreaterEqual(value, 0)
                self.assertLessEqual(value, 100)
                results.append(value)
        self.assertEqual(len(results), 30)
        for i in range(0, 30, 3):
            self.assertGreaterEqual(results[i]+1e-5, results[i+1])
            self.assertGreaterEqual(results[i+1]+1e-5, results[i+2])
