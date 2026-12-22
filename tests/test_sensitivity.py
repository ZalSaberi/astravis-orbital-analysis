import unittest
from dataclasses import replace
from datetime import timedelta
from math import pi, sqrt
from core import Window, Pass
from batch import BatchResult, SatelliteResult, covered_seconds
from demo import ISS, STATION
from sensitivity import (Scenario, nominal_motion, fictional_elements, experiment_cases,
                         run_experiment, observation_row, MU, R)

START=ISS.epoch
END=START+timedelta(hours=1)


def mock_batch(elements, station, start, end, threshold):
    # Deliberately simple controlled geometry surrogate for testing plumbing only.
    duration=100+len(elements)-threshold
    w=Window(start,start+timedelta(seconds=duration))
    p=Pass(w,start+timedelta(seconds=duration/2),45.)
    sats=tuple(SatelliteResult(e.catalog_id,e.name,(p,),False) for e in elements)
    return BatchResult(sats,covered_seconds([w],start,end),(end-start).total_seconds())


class SensitivityTests(unittest.TestCase):
    def test_baseline(self):
        s=Scenario();self.assertEqual((s.count,s.planes),(12,3))
    def test_bad_numeric(self):
        for k,v in [('altitude_km',399),('inclination_deg',181),('phase_fraction',1.1),('mask_deg',90),('altitude_km',float('nan')),('mask_deg',True)]:
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):replace(Scenario(),**{k:v})
    def test_bad_counts(self):
        for k,v in [('count',10),('count',0),('count',102),('planes',0),('planes',13),('count',12.),('planes',True)]:
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):replace(Scenario(),**{k:v})
    def test_kepler_period(self):
        period=86400/nominal_motion(600)
        self.assertAlmostEqual(period,2*pi*sqrt((R+600)**3/MU),places=9)
        self.assertGreater(nominal_motion(450),nominal_motion(750))
        with self.assertRaises(ValueError):nominal_motion(0)
    def test_unique_and_epoch(self):
        e=fictional_elements(Scenario(),START)
        self.assertEqual(len(e),12);self.assertEqual(len({x.catalog_id for x in e}),12)
        self.assertTrue(all(x.epoch==START and x.name.startswith('FICTIONAL-') for x in e))
    def test_planes(self):
        e=fictional_elements(Scenario(),START)
        self.assertEqual([float(e[i].fields['RA_OF_ASC_NODE']) for i in (0,4,8)],[0.,120.,240.])
    def test_slot_spacing(self):
        e=fictional_elements(Scenario(),START)
        self.assertEqual([float(x.fields['MEAN_ANOMALY']) for x in e[:4]],[0.,90.,180.,270.])
        self.assertEqual(float(e[4].fields['MEAN_ANOMALY']),45.)
    def test_no_drag_circular(self):
        e=fictional_elements(Scenario(),START)
        for x in e:
            self.assertTrue(all(float(x.fields[k])==0 for k in ('ECCENTRICITY','BSTAR','MEAN_MOTION_DOT','MEAN_MOTION_DDOT')))
    def test_reproducibility(self):
        self.assertEqual(fictional_elements(Scenario(),START),fictional_elements(Scenario(),START))
    def test_ofat(self):
        cases=experiment_cases();self.assertEqual(len(cases),11)
        base=cases[0][3]
        for _,factor,value,s in cases[1:]:
            self.assertEqual(s,replace(base,**{factor:value}))
            self.assertNotEqual(base,s)
    def test_duplicate_and_invalid_factor(self):
        self.assertEqual(len(experiment_cases(levels={'altitude_km':[600,450,450]})),2)
        with self.assertRaises(ValueError):experiment_cases(levels={'planes':[2]})
    def test_run_metrics_and_deltas(self):
        r=run_experiment(STATION,START,END,levels={'count':[6,18]},batch_runner=mock_batch)
        self.assertEqual(len(r),3);self.assertEqual(r[0].delta_coverage_pp,0.)
        self.assertAlmostEqual(r[2].delta_coverage_pp,100*6/3600)
        self.assertAlmostEqual(r[2].delta_max_gap_s,-6)
        self.assertAlmostEqual(r[0].coverage_percent,r[0].at_least_two_percent)
    def test_row(self):
        r=run_experiment(STATION,START,END,levels={'mask_deg':[20]},batch_runner=mock_batch)
        row=observation_row(r[1]);self.assertEqual(row['mask_deg'],20);self.assertEqual(row['factor'],'mask_deg')
        self.assertNotIn('scenario',row)
    def test_bad_interval_and_partial_batch(self):
        with self.assertRaises(ValueError):run_experiment(STATION,START,START,batch_runner=mock_batch)
        with self.assertRaises(ValueError):run_experiment(STATION,START,START+timedelta(days=2),batch_runner=mock_batch)
        def partial(elements,*args):return mock_batch(elements[:-1],*args)
        with self.assertRaises(ValueError):run_experiment(STATION,START,END,batch_runner=partial)
