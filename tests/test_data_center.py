import csv
import io
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from catalog import Catalog,OMM,read_elements,stamp
from celestrak import refresh,refresh_group,fetch_status,acknowledge_failure,KEY
from data_center import inventory,export_omm,orbit_summary
from demo import ISS,START
from test_catalog import FIELDS
from ui.workspace import arguments,PAGES


def payload(*fields):
    out=io.StringIO(); w=csv.DictWriter(out,fieldnames=list(FIELDS));w.writeheader();w.writerows(fields);return out.getvalue()


class DataCenterTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.cat=Catalog(self.root/'catalog.sqlite3')
        self.fields=dict(FIELDS,EPOCH=START.replace(tzinfo=None).isoformat())
    def pending(self):
        with self.cat.connect() as db: db.execute('INSERT INTO fetch_log VALUES (?,?,?)',(KEY,stamp(START),'PENDING'))
    def test_legacy_pending(self):
        self.pending();s=fetch_status(self.cat,START+timedelta(minutes=10));self.assertEqual(s['state'],'PENDING');self.assertEqual(s['wait_seconds'],6600);self.assertTrue(s['requires_review'])
    def test_pending_requires_confirmation_and_cooldown(self):
        self.pending()
        with self.assertRaises(ValueError):acknowledge_failure(self.cat,now=START+timedelta(hours=3))
        with self.assertRaises(RuntimeError):acknowledge_failure(self.cat,confirmed=True,now=START+timedelta(hours=1))
    def test_recover_preserves_existing_data(self):
        self.cat.add([ISS],'fixture');self.pending();now=START+timedelta(hours=2)
        self.assertEqual(acknowledge_failure(self.cat,confirmed=True,now=now)['state'],'REVIEWED')
        self.assertEqual(len(self.cat.records()),1);self.assertEqual(refresh(self.cat,25544,now=now,fetch=lambda _:payload(self.fields)),1)
        self.assertEqual(fetch_status(self.cat,now)['state'],'OK');self.assertEqual(len(self.cat.records()),2)
    def test_group_import_and_global_cooldown(self):
        calls=[]
        def fake(url):calls.append(url);return payload(self.fields,dict(self.fields,NORAD_CAT_ID='100001'))
        self.assertEqual(refresh_group(self.cat,'weather',fetch=fake,now=START),2)
        self.assertIn('GROUP=weather&FORMAT=CSV',calls[0]);self.assertEqual(len(self.cat.records(latest=True)),2)
        with self.assertRaises(RuntimeError):refresh(self.cat,25544,fetch=fake,now=START+timedelta(hours=1))
        self.assertEqual(len(calls),1)
    def test_invalid_group_no_request(self):
        with self.assertRaises(ValueError):refresh_group(self.cat,'x&FORMAT=TLE',fetch=lambda _:self.fail('network called'))
        self.assertEqual(fetch_status(self.cat)['state'],'NEVER')
    def test_group_atomic_failure(self):
        self.cat.add([ISS],'fixture');bad=dict(self.fields,NORAD_CAT_ID='bad')
        with self.assertRaises(ValueError):refresh_group(self.cat,'weather',fetch=lambda _:payload(self.fields,bad),now=START)
        self.assertEqual(len(self.cat.records()),1);self.assertEqual(fetch_status(self.cat,START)['state'],'FAILED');self.assertIn('Invalid OMM',fetch_status(self.cat,START)['detail'])
    def test_network_failure_diagnostic(self):
        def fail(_):raise OSError('HTTP 403')
        with self.assertRaises(OSError):refresh(self.cat,25544,fetch=fail,now=START)
        self.assertIn('HTTP 403',fetch_status(self.cat,START)['detail'])
        with self.assertRaises(RuntimeError):refresh(self.cat,25544,fetch=lambda _:self.fail('network called'),now=START+timedelta(days=1))
    def test_inventory_leo_and_epoch(self):
        self.cat.add([OMM(self.fields),OMM(dict(self.fields,NORAD_CAT_ID='100001',MEAN_MOTION='1.0'))],'fixture',START)
        result=inventory(self.cat,START);self.assertEqual(result['objects'],2);self.assertEqual(result['fresh_leo'],1)
        self.assertEqual(inventory(self.cat,START+timedelta(days=10))['fresh'],0)
    def test_tle_proxy(self):
        self.cat.add([ISS],'fixture');result=orbit_summary(self.cat.records()[0],START);self.assertTrue(result['leo_proxy']);self.assertGreater(result['perigee_km'],300)
    def test_export_omm(self):
        self.cat.add([OMM(self.fields)],'fixture');path=self.root/'selected.json'
        self.assertEqual(export_omm(self.cat,[25544],path,now=START),1);self.assertEqual(read_elements(path)[0].catalog_id,25544)
        import hashlib
        meta=json.loads(path.with_suffix('.meta.json').read_text());self.assertEqual(meta['records'][0]['source'],'fixture');self.assertEqual(meta['file_sha256'],hashlib.sha256(path.read_bytes()).hexdigest())
    def test_export_stale_or_interval_rejected(self):
        self.cat.add([OMM(self.fields)],'fixture');path=self.root/'selected.json'
        for now,days in [(START+timedelta(days=8),1),(START+timedelta(days=6),2)]:
            with self.assertRaises(ValueError):export_omm(self.cat,[25544],path,now=now,days=days)
        self.assertFalse(path.exists())
    def test_export_missing_duplicate_or_tle(self):
        self.cat.add([ISS],'fixture');path=self.root/'selected.json'
        for ids in ([25544],[123],[25544,25544],[]):
            with self.assertRaises(ValueError):export_omm(self.cat,ids,path,now=START)
        self.assertFalse(path.exists())
    def test_coverage_workspace_file_requires_start(self):
        v={f[0]:f[2] for f in PAGES['coverage'][2]};v['file']='selection.json'
        with self.assertRaises(ValueError):arguments('coverage',v)
        v['start']=START.isoformat();v['days']=2;v['mask']=20
        a=arguments('coverage',v);self.assertIn('selection.json',a);self.assertEqual(a[a.index('--threshold')+1],'20')
    def test_coverage_cli_rejects_stale_file(self):
        from coverage_demo import main
        path=self.root/'selected.json';path.write_text(json.dumps([self.fields]))
        with patch('sys.argv',['coverage_demo.py','--count','1','--file',str(path),'--start',(START+timedelta(days=8)).isoformat()]):
            with self.assertRaises(SystemExit) as exc:main()
        self.assertEqual(exc.exception.code,2)

    def test_batch_cli_rejects_stale_file(self):
        from batch_demo import main
        path=self.root/'selected.json';path.write_text(json.dumps([self.fields]))
        with patch('sys.argv',['batch_demo.py','--count','1','--file',str(path),'--start',(START+timedelta(days=8)).isoformat()]):
            with self.assertRaises(SystemExit) as exc:main()
        self.assertEqual(exc.exception.code,2)
    def test_local_region_output_not_synthetic(self):
        import os
        import coverage_demo as mod
        from coverage_analysis import compare_sites,analyze_region
        from batch import BatchResult,SatelliteResult
        path=self.root/'selected.json';path.write_text(json.dumps([self.fields])); calls=[]
        def runner(elements,station,start,end,threshold):
            self.assertEqual(elements[0].catalog_id,25544);self.assertEqual(start,START);self.assertEqual(threshold,20);calls.append(station)
            return BatchResult((SatelliteResult(25544,'Fixture',(),False),),0,(end-start).total_seconds())
        cwd=Path.cwd()
        try:
            os.chdir(self.root)
            with patch('sys.argv',['coverage_demo.py','--count','1','--rows','1','--cols','1','--file',str(path),'--start',START.isoformat(),'--threshold','20']), patch.object(mod,'compare_sites',side_effect=lambda *a:compare_sites(*a,batch_runner=runner)),patch.object(mod,'analyze_region',side_effect=lambda *a:analyze_region(*a,batch_runner=runner)),patch.object(mod,'synthetic_elements',side_effect=AssertionError('synthetic fallback')):
                mod.main()
            report=json.loads((self.root/'output/coverage_report.json').read_text());self.assertEqual(report['data_kind'],'local_file');self.assertEqual(report['satellite_ids'],[25544]);self.assertEqual(report['threshold_deg'],20);self.assertEqual(len(calls),3);self.assertFalse(report['formal_acceptance'])
        finally:os.chdir(cwd)


if __name__=='__main__':unittest.main()
