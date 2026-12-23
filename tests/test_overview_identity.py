import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import importlib.util
import os
from unittest.mock import patch
from ui.overview_identity import recorded_tests, recorded_validation, CREATOR_LINKS

class OverviewIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name); self.out=self.root/'output'; self.out.mkdir()
    def transcript(self, text, encoding='utf8'):
        (self.out/'test-results-v0.14.txt').write_text(text,encoding=encoding)
    def test_missing(self):
        self.assertEqual(recorded_tests(self.root)[0],'—')
    def test_utf16(self):
        self.transcript('Ran 289 tests in 22.747s\n\nOK\nsubsequent log', 'utf-16')
        self.assertEqual(recorded_tests(self.root)[0],'289/289')
    def test_failed(self):
        self.transcript('Ran 10 tests in 1.0s\n\nFAILED (failures=1, errors=2, skipped=1)\n')
        self.assertEqual(recorded_tests(self.root)[0],'6/10')
    def test_skipped(self):
        self.transcript('Ran 11 tests in 0.1s\n\nOK (skipped=2)\n')
        self.assertEqual(recorded_tests(self.root)[0],'9/11')
    def test_incomplete(self):
        self.transcript('Ran 289 tests in 22.747s\n')
        self.assertEqual(recorded_tests(self.root)[0],'—')
    def test_validation_never_passes(self):
        folder=self.out/'validation'; folder.mkdir()
        for name in ('manifest.json','astravis.csv'): (folder/name).write_bytes(b'example')
        h=hashlib.sha256(b'example').hexdigest()
        report=dict(manifest_sha256=h,astravis_sha256=h,references={'STK':{'status':'MISSING'}})
        p=folder/'acceptance_report.json'; p.write_text(json.dumps(report))
        self.assertEqual(recorded_validation(self.root)[0],'Pending')
        report['references']['STK']['status']='PASS_ON_SUBMITTED_REFERENCE'; p.write_text(json.dumps(report))
        self.assertEqual(recorded_validation(self.root)[0],'Review')
        (folder/'astravis.csv').write_bytes(b'changed')
        self.assertEqual(recorded_validation(self.root)[0],'Pending')
    def test_link_destinations(self):
        self.assertEqual([x[2] for x in CREATOR_LINKS],['https://github.com/ZalSaberi','mailto:Zal.saberi.s@gmail.com','https://www.linkedin.com/in/saberisara/'])

@unittest.skipUnless(importlib.util.find_spec('PyQt6'), 'PyQt6 not installed')
class OverviewQtTests(unittest.TestCase):
    def test_creator_link_clicks(self):
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PyQt6.QtWidgets import QApplication,QPushButton
        from PyQt6.QtGui import QDesktopServices
        from ui.overview_identity import creator_card
        app=QApplication.instance() or QApplication([])
        card=creator_card('v0.14.0')
        buttons=card.findChildren(QPushButton,'creatorLink'); self.assertEqual(len(buttons),3)
        with patch.object(QDesktopServices,'openUrl',return_value=True) as launch:
            for b in buttons: b.click()
            self.assertEqual([c.args[0].toString() for c in launch.call_args_list],[x[2] for x in CREATOR_LINKS])
        card.close()
