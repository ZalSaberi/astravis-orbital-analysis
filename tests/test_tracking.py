import unittest,tempfile,json,csv
from datetime import timedelta
from pathlib import Path
from tracking import camera,xyz,visible,split_dateline,sample_index,load_selection,write_report,generate,START,footprint
from ui.tracking_geometry import globe_pixels
import numpy as np

class TrackingTests(unittest.TestCase):
    def test_camera_center(self):np.testing.assert_allclose(camera(xyz(53,30),53,30),(0,0,1),atol=1e-12)
    def test_camera_orthogonal(self):
        for lon,lat in [(0,0),(53,30),(-80,85)]: self.assertAlmostEqual(np.linalg.norm(camera((1,2,3),lon,lat)),np.sqrt(14))
    def test_occlusion(self):
        self.assertTrue(visible((0,0,1.1)));self.assertFalse(visible((0,0,-1.1)));self.assertTrue(visible((1.1,0,-.1)))
    def test_dateline(self):
        for points,edge in [([(179,10),(-179,12)],180),([(-179,12),(179,10)],-180)]:
            lines=split_dateline(points);self.assertEqual(len(lines),2);self.assertEqual(lines[0][-1],(edge,11));self.assertEqual(lines[1][0],(-edge,11))
    def test_no_dateline(self):self.assertEqual(split_dateline([(0,0),(30,10)]),[[(0,0),(30,10)]])
    def test_index_bounds(self):
        self.assertEqual(sample_index(START,START+timedelta(seconds=19),3),1);self.assertEqual(sample_index(START,START+timedelta(seconds=20),3),2)
        for sec in [-1,21,30]:
            with self.assertRaises(ValueError):sample_index(START,START+timedelta(seconds=sec),3)
    def test_projection_pixels(self):
        tex=np.full((30,60,3),200,dtype=np.uint8);img=globe_pixels(tex,100,53,30);self.assertEqual(img.shape,(100,100,4));self.assertEqual(img[0,0,3],0);self.assertEqual(img[50,50,3],255);self.assertTrue(np.all(img[:,:,:3]<=200))
    def test_catalog_selection(self):
        self.assertEqual(load_selection('unused',[],True)[0][0],25544)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):load_selection(Path(d)/'db', [123],False)
            with self.assertRaises(ValueError):load_selection(Path(d)/'db', [1,1],False)
    def test_footprint_mask(self):
        a=footprint(0,0,420,0);b=footprint(0,0,420,20);self.assertAlmostEqual(a[0][0],0);self.assertGreater(a[0][1],b[0][1]);self.assertAlmostEqual(a[0][1],a[-1][1])
    def test_station_validation(self):
        with self.assertRaisesRegex(ValueError,'station'):generate(load_selection('unused',[],True),START,1,station=(100,0,0))
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            report=dict(start=START.isoformat(),step_s=10,objects=[dict(id=25544,rows=[[1,2,3,4,5,6,7,8,9,10],[2,3,4,5,6,7,8,9,10,11]])]);write_report(report,d)
            self.assertEqual(json.loads((Path(d)/'track.json').read_text()),report)
            with (Path(d)/'track.csv').open() as f: rows=list(csv.reader(f))
            self.assertEqual(len(rows),3);self.assertEqual(len(rows[0]),len(rows[1]));self.assertEqual(rows[2][1],(START+timedelta(seconds=10)).isoformat())

class TrackingOrbitTests(unittest.TestCase):
    def test_historical_samples(self):
        result=generate(load_selection('unused',[],True),START,1);rows=result['objects'][0]['rows'];self.assertEqual(len(rows),361);self.assertTrue(all(350<r[2]<500 for r in rows));self.assertTrue(all(7<r[3]<8 for r in rows))
    def test_reference_consistency(self):
        from orbital_analysis import OrbitalAnalysis
        selection=load_selection('unused',[],True);result=generate(selection,START,1);a=OrbitalAnalysis(selection[0][1]);ref=a.state(START,'ITRS');np.testing.assert_allclose(result['objects'][0]['rows'][0][4:7],ref.position_km,atol=1e-6)
    def test_stale_rejected(self):
        with self.assertRaisesRegex(ValueError,'age guard'):generate(load_selection('unused',[],True),START+timedelta(days=30),1)
