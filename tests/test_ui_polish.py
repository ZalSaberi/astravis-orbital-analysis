"""Independent artwork/geometry checks and optional real Qt layout checks."""
import os
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from ui.branding_geometry import hero_rects, SAFE_TOP, SAFE_BOTTOM, LOGO_SIZE, FOOTER_SIZE
from ui.workspace import ROOT, PAGES

class BannerGeometryTests(unittest.TestCase):
    def test_sizes_and_safe_area(self):
        for w,h in [(650,100),(800,250),(1360,400),(1700,320),(320,250),(1,1)]:
            with self.subTest(w=w,h=h):
                s,d=hero_rects(w,h,1916,821)
                self.assertAlmostEqual(s.w/s.h,d.w/d.h)
                self.assertLessEqual(s.y, SAFE_TOP*821+1e-8)
                self.assertGreaterEqual(s.y+s.h, SAFE_BOTTOM*821-1e-8)
                self.assertGreaterEqual(d.x,-1e-8);self.assertGreaterEqual(d.y,-1e-8)
                self.assertLessEqual(d.x+d.w,w+1e-8);self.assertLessEqual(d.y+d.h,h+1e-8)
    def test_full_width_when_aspect_allows(self):
        _,d=hero_rects(1200,410,1916,821); self.assertAlmostEqual(d.w,1200)
    def test_narrow_preserves_full_image(self):
        s,_=hero_rects(320,300,1916,821);self.assertAlmostEqual(s.h,821)
    def test_invalid_geometry(self):
        with self.assertRaises(ValueError): hero_rects(0,10,1916,821)
    def test_branding_assets(self):
        for key in ['logo','home','reports',*PAGES]:
            root=ET.parse(ROOT/'assets/branding'/f'{key}.svg').getroot()
            dims=LOGO_SIZE if key=='logo' else FOOTER_SIZE
            self.assertEqual((int(root.attrib['width']),int(root.attrib['height'])),dims)
            self.assertNotIn('style',root.attrib)
            self.assertEqual(root.attrib['viewBox'],f'0 0 {dims[0]} {dims[1]}')
            self.assertFalse(any(el.tag.endswith('rect') and el.get('width')==str(dims[0]) for el in root.iter()))

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:
    QApplication=None

@unittest.skipIf(QApplication is None,'PyQt6 not installed')
class PolishQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        cls.app=QApplication.instance() or QApplication([])
    def assert_sidebar_brand(self, w, artwork_type):
        from PyQt6.QtWidgets import QLabel
        brand = w.brand
        self.assertTrue(brand.isVisible())
        self.assertEqual(brand.minimumSize(), brand.maximumSize())
        self.assertTrue(w.side.rect().contains(brand.mapTo(w.side, brand.rect().topLeft())))
        self.assertTrue(w.side.rect().contains(brand.mapTo(w.side, brand.rect().bottomRight())))
        if (ROOT / 'assets/branding/logo_square.png').is_file():
            self.assertIsInstance(brand, QLabel)
            pixmap = brand.pixmap()
            self.assertIsNotNone(pixmap)
            self.assertFalse(pixmap.isNull())
            self.assertGreaterEqual(brand.width(), 80)
            self.assertGreaterEqual(brand.height(), 80)
            self.assertLessEqual(pixmap.deviceIndependentSize().width(), brand.contentsRect().width() + 1)
            self.assertLessEqual(pixmap.deviceIndependentSize().height(), brand.contentsRect().height() + 1)
        else:
            self.assertIsInstance(brand, artwork_type)
            self.assertEqual((brand.width(), brand.height()), LOGO_SIZE)
            self.assertTrue(brand.renderer().isValid())

    def test_artwork_fixed_all_pages_and_themes(self):
        from ui.main_window import MainWindow
        from ui.visual_widgets import BrandArtwork
        w=MainWindow();w.show()
        try:
            for width,height in [(1000,640),(1280,720),(1600,900)]:
                w.resize(width,height);self.app.processEvents()
                for key in w.index:
                    w.navigate(key);self.app.processEvents();page=w.stack.currentWidget()
                    marks = page.findChildren(BrandArtwork)
                    if key == 'home':
                        from PyQt6.QtWidgets import QLabel, QFrame
                        self.assertEqual(len(marks), 0, 'Home uses RFP cards, not the old footer emblem')
                        cards = page.findChildren(QFrame, 'rfpTarget')
                        values = page.findChildren(QLabel, 'rfpValue')
                        self.assertEqual(len(cards), 2)
                        self.assertEqual(len(values), 2)
                        self.assertEqual({v.text() for v in values}, {'≤ 10 s', '≤ 30 s'})
                        for widget in [*cards, *values]:
                            self.assertTrue(widget.isVisible(), key)
                            self.assertTrue(page.rect().contains(widget.mapTo(page, widget.rect().topLeft())), key)
                            self.assertTrue(page.rect().contains(widget.mapTo(page, widget.rect().bottomRight())), key)
                    else:
                        self.assertEqual(len(marks), 1, key)
                        mark = marks[0]
                        self.assertTrue(mark.renderer().isValid())
                        self.assertEqual((mark.width(), mark.height()), FOOTER_SIZE)
                        self.assertTrue(mark.isVisible())
                        self.assertTrue(page.rect().contains(mark.mapTo(page, mark.rect().topLeft())), key)
                        self.assertTrue(page.rect().contains(mark.mapTo(page, mark.rect().bottomRight())), key)
                self.assert_sidebar_brand(w, BrandArtwork)
                w.toggle_theme()
                self.app.processEvents()
                self.assert_sidebar_brand(w, BrandArtwork)
            w.navigate('home');self.app.processEvents();self.assertFalse(w.hero.grab().isNull())
            w.toggle_sidebar();self.assertFalse(w.side.isVisible());w.toggle_sidebar();self.assertTrue(w.side.isVisible())
        finally:w.close()
