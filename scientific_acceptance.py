"""Offline audit of already-produced archival validation evidence; never a live forecast."""
import argparse
import csv
import json
from datetime import datetime, timezone
from math import isfinite, sqrt
from pathlib import Path
from statistics import mean
from validation import (compare, digest, iso, load_manifest, read_json, read_windows,
                        utc, verify_seal, write_json)

PEAK_FIELDS = ('case_id', 'start_utc', 'end_utc', 'peak_elevation_deg')


def peak_path(path):
    return path.with_suffix('.peaks.csv')


def read_peaks(path, windows, manifest):
    expected = {(cid, w.start, w.end) for cid, ws in windows.items() for w in ws}
    masks = {c['case_id']: c['mask_deg'] for c in manifest['cases']}
    found = {}
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        if tuple(reader.fieldnames or ()) != PEAK_FIELDS:
            raise ValueError('Invalid peak CSV header')
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError('Malformed peak row')
            k = (row['case_id'], utc(row['start_utc']), utc(row['end_utc']))
            value = float(row['peak_elevation_deg'])
            if k not in expected or k in found or not isfinite(value) or not masks[k[0]]-0.01 <= value <= 90:
                raise ValueError('Unexpected, duplicate or invalid peak elevation')
            found[k] = value
    if set(found) != expected:
        raise ValueError('Peak table must cover every nonempty access interval')
    return found


def seal_peaks(manifest_path, window_path):
    m = load_manifest(manifest_path)
    windows = read_windows(window_path, m)
    path = peak_path(window_path)
    read_peaks(path, windows, m)
    write_json(Path(str(path)+'.meta.json'), dict(manifest_sha256=digest(manifest_path),
               windows_sha256=digest(window_path), peaks_sha256=digest(path)))


def verified_peaks(manifest_path, window_path, windows, m):
    path = peak_path(window_path)
    expected = dict(manifest_sha256=digest(manifest_path), windows_sha256=digest(window_path), peaks_sha256=digest(path))
    if read_json(Path(str(path)+'.meta.json')) != expected:
        raise ValueError('Peak evidence hashes do not match')
    return read_peaks(path, windows, m)


def stats(values):
    return dict(count=len(values), mean_abs=mean(map(abs, values)) if values else None,
                max_abs=max(map(abs, values)) if values else None,
                rmse=sqrt(mean(v*v for v in values)) if values else None,
                bias=mean(values) if values else None)


def benchmark_check(path):
    if not path.is_file():
        return {'status':'MISSING', 'detail':'No submitted benchmark report.'}
    try:
        r = read_json(path)
        times = r['seconds']
        if not isinstance(times, list) or not times or any(type(t) not in (int,float) or not isfinite(t) or t <= 0 for t in times):
            raise ValueError('Invalid timing samples')
        ids = r['satellite_ids']
        if (r['count'],r['days'],r['runs'],r['threshold_deg']) != (50,1,5,10) or len(times)!=5 or len(ids)!=50 or len(set(ids))!=50:
            raise ValueError('Expected 50 unique objects, one day, five runs, 10 degree mask')
        if abs(float(r['max_seconds'])-max(times))>1e-8 or r['age_warning_count']!=0:
            raise ValueError('Inconsistent maximum or stale elements')
        if (utc(r['end_utc'])-utc(r['start_utc'])).total_seconds()!=86400:
            raise ValueError('Expected 24-hour duration')
        if r['data_kind'] not in ('local_file','synthetic') or not r['dataset_sha256'] or not r['python'] or not r['os'] or not r['versions']:
            raise ValueError('Incomplete workload or environment metadata')
        return {'status':'SYNTHETIC_ONLY' if r['data_kind']=='synthetic' else ('TIMING_ON_SUBMITTED_REPORT_OK' if max(times)<=10 else 'FAIL'),
                'max_seconds':max(times),'seconds':times,'target_met':max(times)<=10,
                'sha256':digest(path),'detail':'Reported timing only; dataset and agreed reference computer require separate review.'}
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:
        return {'status':'INVALID','detail':str(e)}


def audit(folder, stk=None, orekit=None, benchmark=None):
    folder = Path(folder)
    mp, pp = folder/'manifest.json', folder/'astravis.csv'
    result = {'schema':1,'created_utc':datetime.now(timezone.utc).isoformat(), 'formal_acceptance':False,
              'status':'EVIDENCE_INCOMPLETE','references':{}, 'limitations':[
              'Only submitted historical reference evidence is assessed.',
              'Hashes detect changes, not authenticity or independent execution.',
              'No observed orbit truth, communication service or operational certification.',
              'Reference computer, dataset, 100-object stress and regional timing evidence require separate review.']}
    try:
        m=load_manifest(mp)
        if read_json(folder/'astravis.meta.json') != {'manifest_sha256':digest(mp),'csv_sha256':digest(pp)}:
            raise ValueError('ASTRAVIS evidence hashes differ; recompute frozen fixture')
        predicted=read_windows(pp,m)
        result['dataset_kind']=m['dataset_kind']; result['manifest_sha256']=digest(mp); result['astravis_sha256']=digest(pp)
        result['prediction_status']='VERIFIED_FILE'
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:
        m=None; result['prediction_status']='MISSING_OR_INVALID'; result['prediction_detail']=str(e)
    for provider, file in [('STK',stk or folder/'stk.csv'),('Orekit',orekit or folder/'orekit.csv')]:
        path=Path(file)
        if not path.is_file():
            result['references'][provider]={'status':'MISSING'}; continue
        if m is None:
            result['references'][provider]={'status':'BLOCKED_BY_PREDICTION'}; continue
        try:
            meta=verify_seal(mp,path,Path(str(path)+'.meta.json'))
            if meta['provider']!=provider or path.resolve()==pp.resolve() or digest(path)==digest(pp):
                raise ValueError('Provider mismatch or self-reference')
            reference=read_windows(path,m)
            report, rows=compare(m,predicted,reference,provider)
            full=[r for r in rows if r['status']=='MATCHED' and r['full_pass']]
            report['duration_error_s']=stats([r['los_error_s']-r['aos_error_s'] for r in full])
            report['reference_provenance']=meta
            report['peak_status']='MISSING'; report['peak_error_deg']=stats([])
            if peak_path(pp).exists() and peak_path(path).exists():
                try:
                    p=verified_peaks(mp,pp,predicted,m); q=verified_peaks(mp,path,reference,m)
                    if digest(peak_path(pp))==digest(peak_path(path)):
                        raise ValueError('Identical peak file cannot serve as independent evidence')
                    report['peak_error_deg']=stats([p[(r['case_id'],utc(r['predicted_start']),utc(r['predicted_end']))]-q[(r['case_id'],utc(r['reference_start']),utc(r['reference_end']))] for r in full])
                    report['peak_status']='REPORTED' if full else 'NO_FULL_MATCHES'
                except (OSError,ValueError,TypeError,KeyError) as e:
                    report['peak_status']='INVALID'; report['peak_detail']=str(e)
            result['references'][provider]=report
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:
            result['references'][provider]={'status':'INVALID','detail':str(e)}
    result['benchmark']=benchmark_check(Path(benchmark or folder.parent/'batch_50_1d.json'))
    refs=list(result['references'].values())
    if any(r['status'] in ('FAIL','INVALID') or r.get('peak_status')=='INVALID' for r in refs) or result['benchmark']['status'] in ('FAIL','INVALID'):
        result['status']='REVIEW_REQUIRED'
    elif all(r['status']=='PASS_ON_SUBMITTED_REFERENCE' and r['peak_status']=='REPORTED' for r in refs) and result['benchmark']['status']=='TIMING_ON_SUBMITTED_REPORT_OK':
        if refs[0]['reference_provenance']['csv_sha256']==refs[1]['reference_provenance']['csv_sha256']:
            result['status']='REVIEW_REQUIRED'; result['limitations'].append('Both providers submitted identical bytes; inspect independence.')
        else:
            result['status']='SUBMITTED_EVIDENCE_READY_FOR_REVIEW'
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--folder',type=Path,default=Path('output/validation'))
    p.add_argument('--stk',type=Path); p.add_argument('--orekit',type=Path); p.add_argument('--benchmark',type=Path)
    p.add_argument('--seal-peaks',type=Path,help='Operator confirms archived peak CSV from the named source; writes integrity metadata only.')
    a=p.parse_args()
    if a.seal_peaks:
        if a.seal_peaks.resolve()!=(a.folder/'astravis.csv').resolve():
            verify_seal(a.folder/'manifest.json',a.seal_peaks,Path(str(a.seal_peaks)+'.meta.json'))
        seal_peaks(a.folder/'manifest.json',a.seal_peaks); print('PEAK_HASHES_RECORDED'); return
    report=audit(a.folder,a.stk,a.orekit,a.benchmark)
    a.folder.mkdir(parents=True,exist_ok=True)
    write_json(a.folder/'acceptance_report.json',report)
    with (a.folder/'acceptance_summary.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(['evidence','status','AOS max s','LOS max s','duration RMSE s','peak RMSE deg'])
        for name,r in report['references'].items():
            w.writerow([name,r['status'],r.get('aos',{}).get('max_abs_s'),r.get('los',{}).get('max_abs_s'),r.get('duration_error_s',{}).get('rmse'),r.get('peak_error_deg',{}).get('rmse')])
        w.writerow(['Benchmark',report['benchmark']['status'],'','','',''])
    print(report['status']+' | formal_acceptance=false')
    for name,r in report['references'].items(): print(name,r['status'])
    print('Benchmark',report['benchmark']['status'])
    print(a.folder/'acceptance_report.json')

if __name__=='__main__': main()
