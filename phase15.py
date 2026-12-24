"""Frozen public GP dataset and dual-reference acceptance. No network or synthetic fallback."""
import argparse
import csv
import json
import math
import platform
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from time import perf_counter
from importlib.metadata import version
from urllib.parse import urlparse
from core import TLE, Station
from catalog import OMM, read_elements, serialize
from validation import digest, iso, utc, read_json, write_json, load_manifest, seal

DEFAULT = Path('output/phase15')
SOURCE = 'https://celestrak.org/NORAD/elements/gp.php?GROUP=amateur&FORMAT=CSV'
COUNT = 50


def to_tle(e):
    if isinstance(e, TLE):
        return e
    # Export the published GP mean elements to the legacy common interchange.
    # The source record remains archived. All three engines use these same rounded TLEs.
    from sgp4.api import Satrec, WGS72
    from sgp4 import omm
    from sgp4.exporter import export_tle
    sat = Satrec()
    omm.initialize(sat, dict(e.fields), WGS72)
    a, b = export_tle(sat)
    t = TLE(e.name, a, b)
    if int(a[2:7]) != e.catalog_id or abs(t.epoch-e.epoch).total_seconds() > .001:
        raise ValueError('OMM-to-TLE identity or epoch mismatch')
    return t


def leo(e):
    if isinstance(e, TLE):
        motion = float(e.line2[52:63]); ecc = float('0.' + e.line2[26:33]); cid = int(e.line1[2:7])
        if e.line1[7] != 'U': return False
    else:
        motion = float(e.fields['MEAN_MOTION']); ecc = float(e.fields['ECCENTRICITY']); cid = e.catalog_id
        if e.fields['CLASSIFICATION_TYPE'] != 'U': return False
    # Legacy numeric TLE interchange; avoid reserved/synthetic identifiers and non-LEO orbits.
    if not 1 <= cid <= 69999 or e.name.upper().startswith(('SYNTHETIC', 'FIXTURE')): return False
    a = (398600.4418/(motion*2*math.pi/86400)**2)**(1/3)
    return a*(1-ecc)-6378.137 >= 150 and a*(1+ecc)-6378.137 <= 2000


def choose(elements, start=None):
    eligible = [e for e in elements if leo(e)]
    if not eligible: raise ValueError('No eligible public numeric-ID LEO elements')
    if start is None:
        latest = max(e.epoch for e in eligible)
        start = latest.replace(minute=0, second=0, microsecond=0)
        if start < latest: start += timedelta(hours=1)
    end = start + timedelta(days=1)
    # Past elements only; at most 72 hours from epoch throughout the 24h run.
    best = {}
    for e in eligible:
        if not e.epoch <= start or end-e.epoch > timedelta(days=3): continue
        cid = serialize(e)[0]
        if cid not in best or e.epoch > best[cid].epoch: best[cid] = e
    if len(best) < COUNT:
        raise ValueError(f'Only {len(best)} eligible unique LEOs; need 50. Obtain a larger consistent published dataset.')
    selected = [best[cid] for cid in sorted(best)[:COUNT]]
    return selected, start, end


def prepare(source, folder, url, acquired, start, station):
    from validation_demo import prepare as prepare_reference
    if folder.exists(): raise ValueError('Choose a new folder; frozen evidence is never overwritten.')
    u = urlparse(url)
    if u.scheme != 'https' or not u.netloc: raise ValueError('Provide the actual HTTPS source URL')
    if acquired > datetime.now(timezone.utc)+timedelta(minutes=5): raise ValueError('Acquisition time is in the future')
    raw_hash = digest(source)
    original, start, end = choose(read_elements(source), start)
    els = [to_tle(e) for e in original]
    if any(not leo(e) or e.epoch > start+timedelta(milliseconds=1) or end-e.epoch>timedelta(days=3, milliseconds=1) for e in els):
        raise ValueError('Common TLE conversion failed eligibility checks')
    # create evidence once, preserving raw input
    folder.mkdir(parents=True, exist_ok=False)
    raw = folder/('source'+source.suffix.lower()); shutil.copy2(source,raw)
    if digest(raw)!=raw_hash: raise ValueError('Source changed during copy')
    prepare_reference(folder,els,station,start,end,'historical_tle')
    selected = [{'id':serialize(e)[0], 'name':e.name, 'epoch':iso(e.epoch), 'input_format':serialize(e)[1]} for e in original]
    write_json(folder/'dataset_provenance.json',{'schema':1,'source_url':url,'acquired_utc':iso(acquired),
        'source_file':raw.name,'source_sha256':raw_hash,'reference_tle_sha256':digest(folder/'reference_elements.tle'),
        'manifest_sha256':digest(folder/'manifest.json'),'orekit_cases_sha256':digest(folder/'orekit_cases.tsv'),'selected':selected,'selection':'50 lowest eligible unique NORAD IDs; latest epoch per ID; public LEO proxy; no synthetic fallback',
        'conversion':'OMM exported as common legacy TLE when applicable; source precision may be rounded',
        'source_confirmed_by_operator':True,'authenticity':'Operator declaration and hashes, not cryptographic source authentication'})
    print('FROZEN_DATASET_READY', folder, iso(start), iso(end))


def verify(folder):
    p = read_json(folder/'dataset_provenance.json'); m = load_manifest(folder/'manifest.json')
    if m['dataset_kind']!='historical_tle' or p.get('source_confirmed_by_operator') is not True: raise ValueError('Real source declaration required')
    raw = folder/p['source_file']
    if raw.parent.resolve()!=folder.resolve(): raise ValueError('Invalid source filename')
    for file,key in [(raw,'source_sha256'),(folder/'reference_elements.tle','reference_tle_sha256'),(folder/'manifest.json','manifest_sha256'),(folder/'orekit_cases.tsv','orekit_cases_sha256')]:
        if digest(file)!=p[key]: raise ValueError('Frozen evidence changed: '+file.name)
    els=read_elements(folder/'reference_elements.tle')
    start,end=utc(m['start_utc']),utc(m['end_utc'])
    selected,_,_=choose(read_elements(raw), start)
    expected=[to_tle(e) for e in selected]
    if els!=expected or len(els)!=50 or {c['mask_deg'] for c in m['cases']}!={10.,30.} or (end-start).total_seconds()!=86400:
        raise ValueError('Invalid common dataset or workload')
    from validation import make_manifest
    if m!=make_manifest(els,Station(**m['station']),start,end,kind='historical_tle'):
        raise ValueError('Manifest differs from frozen TLE')
    if [serialize(e)[0] for e in els]!=[r['id'] for r in p['selected']]: raise ValueError('Selection metadata differs')
    with (folder/'orekit_cases.tsv').open(encoding='utf-8',newline='') as f:
        rows=list(csv.reader(f,delimiter='\t'))
    st=m['station']
    expected_rows=[['case_id','line1','line2','start_utc','end_utc','lat_deg','lon_deg','height_m','mask_deg']]
    for c in m['cases']:
        expected_rows.append([str(v) for v in (c['case_id'],c['line1'],c['line2'],m['start_utc'],m['end_utc'],st['latitude_deg'],st['longitude_deg'],st['height_m'],c['mask_deg'])])
    if rows!=expected_rows: raise ValueError('Orekit case input differs from manifest')
    return m,els,p


def benchmark(folder):
    from batch import analyze_batch
    m,els,p=verify(folder); start,end=utc(m['start_utc']),utc(m['end_utc']); st=Station(**m['station'])
    times=[]; first=None
    for _ in range(5):
        t=perf_counter(); r=analyze_batch(els,st,start,end,10.); times.append(perf_counter()-t)
        if first is not None and r!=first: raise RuntimeError('Nonrepeatable results')
        first=r
        print(f'Run {len(times)}: {times[-1]:.6f} s')
    report=dict(data_kind='local_file',dataset_sha256=p['reference_tle_sha256'],manifest_sha256=p['manifest_sha256'],
        satellite_ids=[serialize(e)[0] for e in els],count=50,days=1,runs=5,threshold_deg=10,
        start_utc=m['start_utc'],end_utc=m['end_utc'],station=m['station'],seconds=times,max_seconds=max(times),median_seconds=median(times),
        age_warning_count=sum(s.age_warning for s in r.satellites),python=platform.python_version(),os=platform.platform(),cpu=platform.processor(),machine=platform.machine(),
        versions={n:version(n) for n in ('skyfield','sgp4','numpy')},pass_count=r.pass_count,coverage_percent=r.coverage_percent,formal_acceptance=False,
        timing_target='PASS' if max(times)<=10 else 'FAIL')
    write_json(folder/'benchmark.json',report)
    print('BENCHMARK', report['timing_target'])


def audit(folder):
    from scientific_acceptance import audit as previous_audit
    m,els,p=verify(folder)
    r=previous_audit(folder,benchmark=folder/'benchmark.json')
    r['phase15_dataset']=p
    if (folder/'benchmark.json').is_file():
        b=read_json(folder/'benchmark.json')
        if (b.get('dataset_sha256')!=p['reference_tle_sha256'] or b.get('manifest_sha256')!=p['manifest_sha256'] or b.get('satellite_ids')!=[serialize(e)[0] for e in els] or b.get('station')!=m['station'] or b.get('start_utc')!=m['start_utc'] or b.get('end_utc')!=m['end_utc']):
            r['benchmark']={'status':'INVALID','detail':'Benchmark not tied to frozen workload'}; r['status']='REVIEW_REQUIRED'
    r['formal_acceptance']=False
    r['limitations'].append('Both STK and Orekit required by team; final approval is external. No live telemetry.')
    # Keep one independent detailed comparison per provider for review.
    from validation import compare, read_windows, verify_seal
    from validation_demo import write_report
    for provider, ref in r['references'].items():
        if 'reference_provenance' not in ref: continue
        pp=folder/'astravis.csv'; path=folder/(provider.lower()+'.csv')
        report,rows=compare(m,read_windows(pp,m),read_windows(path,m),provider)
        report['reference_provenance']=ref['reference_provenance']
        report['duration_error_s']=ref['duration_error_s']; report['peak_error_deg']=ref['peak_error_deg']; report['peak_status']=ref['peak_status']
        write_report(folder,report,rows,provider.lower())
    write_json(folder/'phase15_acceptance.json',r)
    with (folder/'phase15_summary.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(['provider','status','AOS max s','LOS max s','duration RMSE s','peak RMSE deg'])
        for name,ref in r['references'].items():
            w.writerow([name,ref['status'],ref.get('aos',{}).get('max_abs_s'),ref.get('los',{}).get('max_abs_s'),ref.get('duration_error_s',{}).get('rmse'),ref.get('peak_error_deg',{}).get('rmse')])
        w.writerow(['Benchmark',r['benchmark']['status']])
    print(r['status']); print('STK:',r['references']['STK']['status']); print('Orekit:',r['references']['Orekit']['status']); print('Benchmark:',r['benchmark']['status']); print(folder/'phase15_acceptance.json')


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--folder',type=Path,default=DEFAULT)
    cmd=ap.add_subparsers(dest='cmd',required=True)
    p=cmd.add_parser('prepare'); p.add_argument('--file',required=True,type=Path); p.add_argument('--source-url',required=True); p.add_argument('--acquired-utc',required=True); p.add_argument('--start'); p.add_argument('--confirm-public-source',required=True,action='store_true'); p.add_argument('--lat',type=float,default=36.3); p.add_argument('--lon',type=float,default=59.6); p.add_argument('--height-m',type=float,default=0.)
    cmd.add_parser('compute'); cmd.add_parser('benchmark'); cmd.add_parser('audit'); cmd.add_parser('run-local')
    p=cmd.add_parser('seal'); p.add_argument('--provider',choices=['STK','Orekit'],required=True); p.add_argument('--version',required=True); p.add_argument('--note',required=True); p.add_argument('--confirmed-settings',required=True,action='store_true')
    a=ap.parse_args(); f=a.folder
    if a.cmd=='prepare': prepare(a.file,f,a.source_url,utc(a.acquired_utc),utc(a.start) if a.start else None,Station(a.lat,a.lon,a.height_m))
    else:
        verify(f)
        if a.cmd=='compute':
            from validation_demo import compute
            compute(f)
        elif a.cmd=='benchmark': benchmark(f)
        elif a.cmd=='run-local':
            from validation_demo import compute
            compute(f); benchmark(f); audit(f)
        elif a.cmd=='audit': audit(f)
        else:
            from scientific_acceptance import seal_peaks
            path=f/(a.provider.lower()+'.csv'); seal_peaks(f/'manifest.json',path)
            seal(f/'manifest.json',path,Path(str(path)+'.meta.json'),a.provider,a.version,a.note)
            print('REFERENCE_HASHES_RECORDED (operator attestation)')

if __name__=='__main__':
    try: main()
    except (ValueError,OSError,RuntimeError,ImportError,KeyError) as e: sys.exit(f'{type(e).__name__}: {e}')
