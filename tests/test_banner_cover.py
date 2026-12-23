import unittest
from ui.banner_geometry import cover_rect

class BannerCoverTests(unittest.TestCase):
    def test_full_bleed_aspect(self):
        for w,h in [(650,100),(800,250),(1360,400),(1700,320),(320,250),(3840,600),(1,1)]:
            with self.subTest(w=w,h=h):
                s=cover_rect(w,h,2172,724)
                self.assertAlmostEqual(s.w/s.h,w/h)
                self.assertGreaterEqual(s.x,0)
                self.assertGreaterEqual(s.y,0)
                self.assertLessEqual(s.x+s.w,2172+1e-8)
                self.assertLessEqual(s.y+s.h,724+1e-8)
    def test_native_ratio(self):
        s=cover_rect(2172,724,2172,724)
        self.assertEqual((s.x,s.y,s.w,s.h),(0,0,2172,724))
    def test_wide_crops_vertically(self):
        s=cover_rect(1700,300,2172,724)
        self.assertEqual(s.w,2172)
        self.assertLess(s.h,724)
    def test_narrow_crops_horizontally(self):
        s=cover_rect(800,400,2172,724)
        self.assertEqual(s.h,724)
        self.assertGreater(s.x,0)
        self.assertLess(s.w,2172)
    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            cover_rect(0,100,2172,724)
