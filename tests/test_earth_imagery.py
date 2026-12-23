import unittest
from urllib.parse import urlparse,parse_qs
import numpy as np
from pathlib import Path
from earth_imagery import imagery_url,validate_png,WIDTH,HEIGHT,LAYER
from ui.tracking_geometry import globe_pixels

class ImageryTests(unittest.TestCase):
    def test_wms_axis_order(self):
        q=parse_qs(urlparse(imagery_url('2024-01-03')).query)
        self.assertEqual(q['BBOX'],['-90,-180,90,180']);self.assertEqual(q['CRS'],['EPSG:4326']);self.assertEqual(q['TIME'],['2024-01-03']);self.assertEqual(q['LAYERS'],[LAYER]);self.assertEqual(q['WIDTH'],[str(WIDTH)])
    def test_invalid_date(self):
        for d in ('2024-02-31','2099-01-01','20240103','../../x'):
            with self.assertRaises(ValueError):imagery_url(d)
    def test_error_response_rejected(self):
        with self.assertRaises(ValueError):validate_png(b'<ServiceException>no data</ServiceException>')
    def test_dimensions(self):
        h=b'\x89PNG\r\n\x1a\n'+b'\0\0\0\rIHDR';tail=b'\0'*9
        validate_png(h+WIDTH.to_bytes(4,'big')+HEIGHT.to_bytes(4,'big')+tail)
        with self.assertRaises(ValueError):validate_png(h+(10).to_bytes(4,'big')+HEIGHT.to_bytes(4,'big')+tail)
    def test_texture_exists(self):
        f=Path(__file__).resolve().parents[1]/'assets/maps/blue_marble.jpg';self.assertGreater(f.stat().st_size,1_000_000);self.assertEqual(f.read_bytes()[:2],b'\xff\xd8')
    def test_globe_wrap_and_alpha(self):
        t=np.zeros((20,40,3),dtype=np.uint8);t[:,:,1]=180;t[:,0,0]=255;t[:,-1,0]=255
        a=globe_pixels(t,101,180,0);b=globe_pixels(t,101,-180,0)
        np.testing.assert_array_equal(a,b);self.assertEqual(a[0,0,3],0);self.assertEqual(a[50,50,3],255);self.assertTrue(np.any((a[:,:,3]>0)&(a[:,:,3]<255)))
    def test_bilinear_interpolation(self):
        t=np.zeros((4,4,3),dtype=np.uint8);t[:,2:,:]=200
        a=globe_pixels(t,101,0,0);self.assertGreater(a[50,50,0],70);self.assertLess(a[50,50,0],110)

try:
    from PyQt6.QtGui import QImage
except ImportError: QImage=None

@unittest.skipIf(QImage is None,'PyQt6 not installed')
class ImageryQtTests(unittest.TestCase):
    def test_cache_and_decode(self):
        import tempfile
        from PyQt6.QtGui import QColor
        from earth_imagery import fetch_imagery
        with tempfile.TemporaryDirectory() as d:
            img=QImage(WIDTH,HEIGHT,QImage.Format.Format_RGB32)
            img.fill(QColor('navy'))
            for i in range(32):
                for j in range(16):img.setPixelColor(i*64+32,j*64+32,QColor(i*7,j*15,100))
            p=Path(d)/'fixture.png';self.assertTrue(img.save(str(p)));payload=p.read_bytes();calls=[]
            def fetch(url):calls.append(url);return payload
            a=fetch_imagery('2024-01-03',d,fetch);b=fetch_imagery('2024-01-03',d,fetch)
            self.assertEqual(a,b);self.assertEqual(len(calls),1)
