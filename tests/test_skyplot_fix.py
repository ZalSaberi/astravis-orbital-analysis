import unittest
from ui.skyplot_geometry import angles, polar_xy, visible_segments


def row(az,el):return [0]*7+[az,el,1]

class SkyplotTests(unittest.TestCase):
    def test_orientation(self):
        for az,expected in [(0,(0,-1)),(90,(1,0)),(180,(0,1)),(270,(-1,0))]:
            for a,b in zip(polar_xy(az,0),expected):self.assertAlmostEqual(a,b)
    def test_zenith(self):self.assertEqual(polar_xy(45,90),(0,0))
    def test_hidden(self):self.assertEqual(visible_segments([row(0,-20),row(10,-1)]),[])
    def test_gaps(self):self.assertEqual([len(s) for s in visible_segments([row(0,20),row(1,-1),row(2,30),row(3,40)])],[1,2])
    def test_mask(self):self.assertEqual([len(s) for s in visible_segments([row(0,5),row(1,10),row(2,15),row(3,5)],10)],[2])
    def test_invalid(self):
        for r in ([],row(0,float('nan')),row(0,91)):self.assertIsNone(angles(r))
    def test_wrap(self):
        a,b=visible_segments([row(359,20),row(1,20)])[0]
        self.assertLess(abs(a[0]-b[0]),.03)
