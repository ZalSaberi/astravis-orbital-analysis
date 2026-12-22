import csv
import io
import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from catalog import OMM, Catalog, parse_tle, parse_omm, read_elements
from celestrak import refresh
from demo import ISS, START

# Equivalent historical fixture, transcribed from the documented ISS TLE.
FIELDS = dict(OBJECT_NAME='ISS (ZARYA)', OBJECT_ID='1998-067A',
              EPOCH=ISS.epoch.replace(tzinfo=None).isoformat(),
              MEAN_MOTION='15.49815350', ECCENTRICITY='0.0003572',
              INCLINATION='51.6498', RA_OF_ASC_NODE='109.4756',
              ARG_OF_PERICENTER='55.9686', MEAN_ANOMALY='274.8005',
              EPHEMERIS_TYPE='0', CLASSIFICATION_TYPE='U', NORAD_CAT_ID='25544',
              ELEMENT_SET_NO='508', REV_AT_EPOCH='86847', BSTAR='0.000182',
              MEAN_MOTION_DOT='0.00009878', MEAN_MOTION_DDOT='0')


def csv_text(fields=FIELDS):
    out=io.StringIO(); w=csv.DictWriter(out,fieldnames=list(fields)); w.writeheader(); w.writerow(fields)
    return out.getvalue()


class FormatTests(unittest.TestCase):
    def test_tle_three_lines(self):
        self.assertEqual(parse_tle('\n'.join([ISS.name,ISS.line1,ISS.line2])),[ISS])

    def test_tle_two_lines(self):
        self.assertEqual(parse_tle(ISS.line1+'\n'+ISS.line2)[0].name,'NORAD 25544')

    def test_tle_incomplete(self):
        with self.assertRaises(ValueError): parse_tle(ISS.line1)

    def test_csv_json_equivalent(self):
        a,=parse_omm(csv_text(),'csv'); b,=parse_omm(json.dumps([FIELDS]),'json')
        self.assertEqual(a.fields,b.fields); self.assertEqual(a.epoch,ISS.epoch)

    def test_omm_large_id_storage(self):
        self.assertEqual(OMM(dict(FIELDS,NORAD_CAT_ID='100001')).catalog_id,100001)

    def test_bad_omm(self):
        for change in ({'ECCENTRICITY':'1'},{'MEAN_MOTION':'NaN'},{'MEAN_MOTION':'0'},
                       {'REF_FRAME':'GCRF'},{'TIME_SYSTEM':'TAI'},{'EPOCH':'bad'},
                       {'NORAD_CAT_ID':'0'},{'INCLINATION':'181'}, {'MEAN_MOTION_DOT':'inf'}):
            with self.subTest(change=change), self.assertRaises(ValueError): OMM(dict(FIELDS,**change))

    def test_missing_field(self):
        f=FIELDS.copy(); del f['BSTAR']
        with self.assertRaises(ValueError): OMM(f)

    def test_empty_and_malformed(self):
        for value,fmt in [('[]','json'),('{}','json'),('No GP data found','csv'),('', 'csv')]:
            with self.subTest(value=value), self.assertRaises(ValueError): parse_omm(value,fmt)

    def test_immutable_copy(self):
        f=FIELDS.copy(); obj=OMM(f); f['OBJECT_NAME']='other'
        self.assertEqual(obj.name,ISS.name)
        with self.assertRaises(TypeError): obj.fields['OBJECT_NAME']='other'

    def test_local_file(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'data.csv'; path.write_text(csv_text(),encoding='utf-8-sig')
            self.assertEqual(read_elements(path)[0].catalog_id,25544)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'catalog.sqlite3'; self.cat=Catalog(self.path)

    def test_persistence_roundtrip(self):
        self.cat.add([ISS],'fixture',START)
        r,=Catalog(self.path).records(); self.assertEqual(r.element(),ISS)
        self.assertEqual(r.received_at,START); self.assertEqual(r.epoch,ISS.epoch)

    def test_omm_roundtrip(self):
        o=OMM(FIELDS); self.cat.add([o],'fixture',START)
        self.assertEqual(self.cat.records()[0].element().fields,o.fields)

    def test_duplicate(self):
        self.assertEqual(self.cat.add([ISS,ISS],'fixture',START),1)
        self.assertEqual(self.cat.add([ISS],'fixture',START+timedelta(days=1)),0)
        self.assertEqual(len(self.cat.records()),1)

    def test_latest_by_epoch_not_import(self):
        recent=OMM(dict(FIELDS,EPOCH='2014-01-21T00:00:00'))
        self.cat.add([recent],'newer epoch',START)
        self.cat.add([ISS],'later import',START+timedelta(days=1))
        self.assertEqual(len(self.cat.records()),2)
        self.assertEqual(self.cat.records(latest=True)[0].source,'newer epoch')

    def test_search(self):
        self.cat.add([ISS,OMM(dict(FIELDS,NORAD_CAT_ID='100001',OBJECT_NAME='Example'))],'fixture',START)
        self.assertEqual(len(self.cat.search('zarya')),1)
        self.assertEqual(self.cat.search('100001')[0].name,'Example')
        self.assertEqual(self.cat.search('nonexistent'),[])

    def test_age(self):
        self.cat.add([ISS],'fixture',START); r,=self.cat.records()
        self.assertEqual(r.status(START),'WITHIN_AGE_LIMIT')
        self.assertEqual(r.status(START+timedelta(days=10)),'AGE_WARNING')
        self.assertEqual(r.status(START-timedelta(days=20)),'AGE_WARNING')

    def test_atomic_invalid_batch(self):
        with self.assertRaises(TypeError): self.cat.add([ISS,object()],'fixture',START)
        self.assertEqual(self.cat.records(),[])

    def test_mock_fetch_and_cooldown(self):
        calls=[]
        def fake(url): calls.append(url); return csv_text()
        self.assertEqual(refresh(self.cat,25544,fetch=fake,now=START),1)
        with self.assertRaises(RuntimeError): refresh(Catalog(self.path),25544,fetch=fake,now=START+timedelta(hours=1))
        self.assertEqual(len(calls),1); self.assertIn('FORMAT=CSV',calls[0])
        self.assertEqual(refresh(self.cat,25544,fetch=fake,now=START+timedelta(hours=2)),0)

    def test_failed_fetch_preserves_cache_and_blocks_retry(self):
        self.cat.add([ISS],'fixture',START)
        def fail(url): raise OSError('simulated outage')
        with self.assertRaises(OSError): refresh(self.cat,25544,fetch=fail,now=START)
        with self.assertRaises(RuntimeError): refresh(self.cat,25544,fetch=lambda url: csv_text(),now=START+timedelta(days=1))
        self.assertEqual(len(self.cat.records()),1)

    def test_wrong_id_rejected(self):
        with self.assertRaises(ValueError): refresh(self.cat,123,fetch=lambda url: csv_text(),now=START)
        self.assertEqual(self.cat.records(),[])


if __name__=='__main__': unittest.main()
