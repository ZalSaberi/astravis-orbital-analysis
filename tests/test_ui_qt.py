"""Offscreen widget smoke and asynchronous subprocess integration."""
import os
import time
import unittest
from unittest.mock import patch
try:
    import PyQt6.QtWidgets
except ImportError:
    PyQt6 = None

@unittest.skipIf(PyQt6 is None,'PyQt6 not installed')
class QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PyQt6.QtWidgets import QApplication
        cls.app=QApplication.instance() or QApplication([])
    def test_navigation_and_theme(self):
        from ui.main_window import MainWindow
        w=MainWindow()
        for key in w.index:
            w.navigate(key); self.assertEqual(w.stack.currentIndex(),w.index[key])
        w.toggle_theme(); self.assertEqual(w.theme,'light'); w.toggle_theme(); self.assertEqual(w.theme,'dark'); w.close()
    def test_process_completion(self):
        from ui.main_window import MainWindow
        w=MainWindow()
        try:
            with patch('ui.main_window.arguments',return_value=['-c','print("ASTRAVIS_PROCESS_OK")']): w.run('tests','tests')
            until=time.monotonic()+10
            while w.process is not None and time.monotonic()<until:
                self.app.processEvents(); time.sleep(.01)
            self.assertIsNone(w.process); self.assertIn('ASTRAVIS_PROCESS_OK',w.logs['tests'].toPlainText()); self.assertEqual(w.status.text(),'Completed')
        finally:
            if w.process:
                w.cancel(); w.process.waitForFinished(2000) if w.process else None
            w.close()
    def test_fixed_viewport_sizes(self):
        from PyQt6.QtWidgets import QScrollArea
        from ui.main_window import MainWindow
        w=MainWindow(); w.show()
        try:
            for width,height in ((1000,640),(1280,720),(1600,900)):
                w.resize(width,height); self.app.processEvents()
                for key in w.index:
                    w.navigate(key); self.app.processEvents(); page=w.stack.currentWidget()
                    self.assertNotIsInstance(page,QScrollArea)
                    self.assertEqual(page.size(),w.stack.contentsRect().size())
                self.assertEqual(w.size().width(),width); self.assertEqual(w.size().height(),height)
        finally: w.close()
    def test_chart_render_and_tabs(self):
        from ui.main_window import MainWindow
        from ui.charts import bars
        w=MainWindow()
        try:
            with patch('ui.main_window.views',return_value=[('Model MAE',bars('MAE','Test fixture',[('RF',6.24)]))]):
                w.navigate('ml')
                select,chart=w.chart_controls['ml']; self.assertEqual(select.currentText(),'Model MAE'); self.assertTrue(chart.renderer().isValid())
                self.assertEqual(w.result_tabs['ml'].count(),3)
        finally: w.close()
