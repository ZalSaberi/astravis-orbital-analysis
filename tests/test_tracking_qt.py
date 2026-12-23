import os,unittest
try:
    from PyQt6.QtWidgets import QApplication
except ImportError: QApplication=None
@unittest.skipIf(QApplication is None,'PyQt6 not installed')
class TrackingQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen');cls.app=QApplication.instance() or QApplication([])
    def test_navigation_and_render(self):
        from ui.main_window import MainWindow
        from demo import START
        w=MainWindow();w.show();w.navigate('tracking');self.app.processEvents();p=w.tracking
        try:
            report=dict(mode='historical',start=START.isoformat(),step_s=10,objects=[dict(id=25544,name='Test fixture',epoch=START.isoformat(),source='test',received=None,age_days=0,rows=[[53,30,420,7.6,4000,4000,3500],[54,31,420,7.6,3900,4100,3500]])]);p.report=report;p.map.set_report(report);p.globe.set_report(report);p.slider.setRange(0,1);p.slider.setValue(1)
            self.assertEqual(p.table.rowCount(),1);self.assertEqual(p.table.item(0,1).text(),'31.00000')
            for i,c in enumerate([p.map,p.globe]):
                p.tabs.setCurrentIndex(i);self.app.processEvents();self.assertFalse(c.grab().isNull())
            self.assertEqual(p.globe.index,1);p.reset_view()
        finally:w.close()

    def test_mode_change_clears_historical_track(self):
        from ui.tracking_page import TrackingPage
        p=TrackingPage()
        try:
            p.report={'mode':'historical'};p.map.report=p.report;p.globe.report=p.report;p.clock.setText('2014-01-23 UTC');p.mode.setCurrentIndex(2)
            self.assertIsNone(p.report);self.assertIsNone(p.map.report);self.assertIsNone(p.globe.report);self.assertEqual(p.clock.text(),'UTC —');self.assertFalse(p.follow)
        finally:p.close()
