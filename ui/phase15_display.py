"""Read-only presentation of Phase 15's submitted evidence, not a fresh audit."""
import hashlib
import json
import math
from pathlib import Path

PASS = 'PASS_ON_SUBMITTED_REFERENCE'
TIMING = 'TIMING_ON_SUBMITTED_REPORT_OK'
READY = 'SUBMITTED_EVIDENCE_READY_FOR_REVIEW'


def _json(path):
    if path.stat().st_size > 2_000_000:
        raise ValueError(f'Oversized report: {path.name}')
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError(f'Invalid report: {path.name}')
    return data


def _digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def _require(condition, detail):
    if not condition:
        raise ValueError(detail)


def _number(value):
    _require(type(value) in (float, int) and math.isfinite(value) and value >= 0,
             'Invalid nonnegative metric')
    return value


def _match(path, expected):
    _require(isinstance(expected, str) and _digest(path) == expected,
             'Evidence hash differs: ' + path.name)


def load_phase15(root):
    """Require a current, internally consistent report and its local evidence.

    This checks recorded hashes and summary fields. It does not recompute the
    numerical comparison or establish authenticity, observed truth, or approval.
    """
    f = Path(root) / 'output' / 'phase15'
    r = _json(f/'phase15_acceptance.json')
    p = _json(f/'dataset_provenance.json')
    _require(r['schema'] == 1 and r['formal_acceptance'] is False
             and r['dataset_kind'] == 'historical_tle'
             and r['prediction_status'] == 'VERIFIED_FILE'
             and r['phase15_dataset'] == p and p['source_confirmed_by_operator'] is True,
             'Phase 15 audit/dataset metadata differs')
    source = f/p['source_file']
    _require(source.resolve().parent == f.resolve(), 'Invalid source path')
    for path, key in [(source,'source_sha256'),(f/'reference_elements.tle','reference_tle_sha256'),
                      (f/'manifest.json','manifest_sha256'),(f/'orekit_cases.tsv','orekit_cases_sha256')]:
        _match(path,p[key])
    manifest_hash = r['manifest_sha256']
    _require(manifest_hash == p['manifest_sha256'], 'Manifest hash differs')
    m = _json(f/'manifest.json')
    ids = [row['id'] for row in p['selected']]
    _require(len(ids) == len(set(ids)) == 50 and len(m['cases']) == 100
             and {c['mask_deg'] for c in m['cases']} == {10.,30.}, 'Unexpected Phase 15 workload')
    pred = r['astravis_sha256']
    _match(f/'astravis.csv',pred)
    _require(_json(f/'astravis.meta.json') == {'manifest_sha256':manifest_hash,'csv_sha256':pred},
             'Prediction seal differs')
    refs = r['references']
    _require(set(refs) == {'STK','Orekit'}, 'Unexpected reference set')
    seen = {pred}
    for name in ('STK','Orekit'):
        ref = refs[name]
        if ref['status'] != PASS:
            continue
        meta = ref['reference_provenance']; stem = name.lower(); raw = f/(stem+'.csv')
        _require(meta == _json(f/(stem+'.csv.meta.json')) and meta['provider'] == name
                 and meta['settings_confirmed_by_operator'] is True
                 and meta['manifest_sha256'] == manifest_hash, 'Reference seal differs: '+name)
        _match(raw,meta['csv_sha256'])
        _require(meta['csv_sha256'] not in seen,'Identical submitted reference bytes')
        seen.add(meta['csv_sha256'])
        detail = _json(f/(stem+'_report.json'))
        for key in ('status','case_count','matched','missed','extra','ambiguous_rows','aos','los','duration_error_s','peak_error_deg','peak_status','reference_provenance'):
            _require(detail[key] == ref[key], 'Reference summary differs: '+name+' '+key)
        _require(ref['case_count'] == 100 and ref['matched'] == ref['predicted_windows'] == ref['reference_windows']
                 and ref['full_matched_passes'] >= 30 and ref['sample_requirement_met'] is True
                 and ref['threshold_s'] == 30
                 and all(ref[k] == 0 for k in ('missed','extra','ambiguous_rows','boundary_mismatches'))
                 and max(_number(ref[k]['max_abs_s']) for k in ('aos','los')) <= 30,
                 'Reference pass fields inconsistent: '+name)
        if ref['peak_status'] == 'REPORTED':
            for s, w_hash in ((stem, meta['csv_sha256']),('astravis',pred)):
                peak = f/(s+'.peaks.csv'); pm = _json(f/(s+'.peaks.csv.meta.json'))
                _require(pm['manifest_sha256'] == manifest_hash and pm['windows_sha256'] == w_hash,
                         'Peak seal differs: '+s)
                _match(peak,pm['peaks_sha256'])
            _number(ref['peak_error_deg']['rmse'])
        _number(ref['duration_error_s']['rmse'])
    b = r['benchmark']
    if b['status'] == TIMING:
        _match(f/'benchmark.json',b['sha256']); raw = _json(f/'benchmark.json')
        times = [_number(x) for x in raw['seconds']]
        _require(raw['data_kind']=='local_file' and raw['satellite_ids']==ids
                 and raw['manifest_sha256']==manifest_hash and raw['dataset_sha256']==p['reference_tle_sha256']
                 and raw['station']==m['station'] and raw['start_utc']==m['start_utc'] and raw['end_utc']==m['end_utc']
                 and (raw['count'],raw['days'],raw['runs'],raw['threshold_deg'])==(50,1,5,10)
                 and raw['age_warning_count']==0 and len(times)==5 and min(times)>0
                 and times==b['seconds'] and max(times)==raw['max_seconds']==b['max_seconds']<=10
                 and b['target_met'] is True, 'Benchmark summary differs')
    complete = all(v['status']==PASS and v.get('peak_status')=='REPORTED' for v in refs.values()) and b['status']==TIMING
    _require((r['status']==READY)==complete,'Phase 15 review status inconsistent')
    return r


def phase15_state(root):
    try:
        return load_phase15(root), ''
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError) as exc:
        return None, str(exc)


def reference_rows(report):
    rows=[]
    for name in ('STK','Orekit'):
        r=report['references'][name]
        rows.append([name,r['status'],r.get('matched','—'),r.get('aos',{}).get('max_abs_s','—'),
                     r.get('los',{}).get('max_abs_s','—'),r.get('duration_error_s',{}).get('rmse','—'),
                     r.get('peak_error_deg',{}).get('rmse','—')])
    return rows


def maximum_discrepancy(report):
    refs=report['references'].values()
    values=[v[k]['max_abs_s'] for v in refs if v['status']==PASS for k in ('aos','los')]
    return max(values) if values else None
