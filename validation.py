"""Offline geometric-access validation: frozen TLE scenarios and independent CSV reports.
No external reference results are generated or assumed by this module.
"""
import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import sqrt, isfinite
from pathlib import Path
from statistics import mean
from core import TLE, Station, as_utc, validate_interval

FIELDS = ('case_id', 'start_utc', 'end_utc')
SETTINGS = 'SGP4 / WGS84 geodetic / UTC / geometric elevation / no refraction, terrain or signal delay'


def iso(t):
    return as_utc(t).isoformat(timespec='microseconds').replace('+00:00', 'Z')


def utc(s):
    t = datetime.fromisoformat(s.replace('Z', '+00:00'))
    if t.utcoffset() != timedelta(0):
        raise ValueError('Explicit UTC timestamps required (Z or +00:00).')
    return t


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def make_manifest(elements, station, start, end, masks=(10, 30), kind='synthetic_fixture'):
    start, end = validate_interval(start, end)
    elements = list(elements)
    masks = tuple(float(m) for m in masks)
    if not isinstance(station, Station) or not 1 <= len(elements) <= 100:
        raise ValueError('Expected station and 1-100 TLEs.')
    if end-start > timedelta(days=7) or not masks or len(masks) != len(set(masks)):
        raise ValueError('Invalid scenario duration or duplicate masks.')
    if not all(isfinite(m) and 0 <= m < 90 for m in masks):
        raise ValueError('Invalid elevation mask.')
    if kind not in ('synthetic_fixture', 'historical_tle'):
        raise ValueError('Unknown dataset kind.')
    if any(not isinstance(e, TLE) for e in elements):
        raise ValueError('Validation v0.8 accepts numeric-ID TLEs only.')
    ids = [int(e.line1[2:7]) for e in elements]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate satellite ID.')
    if any(max(abs(start-e.epoch), abs(end-e.epoch)) > timedelta(days=7) for e in elements):
        raise ValueError('Scenario must be within seven days of every TLE epoch.')
    cases = []
    for i, mask in enumerate(masks, 1):
        for cid, e in zip(ids, elements):
            cases.append(dict(case_id=f'{cid:05d}-M{i:02d}', satellite_id=cid, name=e.name,
                              line1=e.line1, line2=e.line2, mask_deg=mask))
    return dict(schema=1, dataset_kind=kind, settings=SETTINGS,
                start_utc=iso(start), end_utc=iso(end), station=dict(latitude_deg=station.latitude_deg,
                longitude_deg=station.longitude_deg, height_m=station.height_m), cases=cases)


def load_manifest(path):
    m = read_json(path)
    if m.get('schema') != 1 or m.get('settings') != SETTINGS:
        raise ValueError('Unsupported manifest schema or settings.')
    start, end = validate_interval(utc(m['start_utc']), utc(m['end_utc']))
    station = Station(**m['station'])
    unique = {}
    masks = []
    for c in m['cases']:
        e = TLE(c['name'], c['line1'], c['line2'])
        cid = int(e.line1[2:7])
        if cid != c['satellite_id'] or (cid in unique and unique[cid] != e):
            raise ValueError('Inconsistent satellite data.')
        unique[cid] = e
        if c['mask_deg'] not in masks:
            masks.append(c['mask_deg'])
    # Rebuild the complete Cartesian product, checking IDs and immutable settings.
    expected = make_manifest(unique.values(), station, start, end, masks, m['dataset_kind'])
    if m != expected:
        raise ValueError('Manifest differs from complete canonical case list.')
    return m


@dataclass(frozen=True)
class Interval:
    start: datetime
    end: datetime

    def __post_init__(self):
        a, b = validate_interval(self.start, self.end)
        object.__setattr__(self, 'start', a)
        object.__setattr__(self, 'end', b)


def write_windows(path, cases):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for cid, windows in cases.items():
            if not windows:
                w.writerow((cid, '', ''))
            for p in windows:
                w.writerow((cid, iso(p.start), iso(p.end)))


def read_windows(path, manifest):
    start, end = utc(manifest['start_utc']), utc(manifest['end_utc'])
    ids = {c['case_id'] for c in manifest['cases']}
    result, empty = {}, set()
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, strict=True)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f'Expected CSV header {FIELDS}.')
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError('Malformed CSV row.')
            cid, a, b = (row[k].strip() for k in FIELDS)
            if cid not in ids or cid in empty:
                raise ValueError(f'Unknown or repeated empty case {cid}.')
            windows = result.setdefault(cid, [])
            if not a and not b:
                if windows:
                    raise ValueError('Empty case mixed with access windows.')
                empty.add(cid)
                continue
            if not a or not b:
                raise ValueError('Both interval endpoints are required.')
            p = Interval(utc(a), utc(b))
            if not start <= p.start < p.end <= end:
                raise ValueError(f'Window outside scenario: {cid}.')
            windows.append(p)
    if set(result) != ids:
        raise ValueError(f'Missing case reports: {sorted(ids-set(result))}. Empty cases need explicit rows.')
    for cid, windows in result.items():
        windows.sort(key=lambda p: p.start)
        if any(a.end >= b.start for a, b in zip(windows, windows[1:])):
            raise ValueError(f'Overlapping, touching or duplicate windows in {cid}.')
    return result


def metrics(values):
    return dict(count=len(values), mean_abs_s=mean(map(abs, values)) if values else None,
                max_abs_s=max(map(abs, values)) if values else None,
                rmse_s=sqrt(mean(x*x for x in values)) if values else None,
                bias_s=mean(values) if values else None)


def compare(manifest, predicted, reference, provider='SELF_CHECK'):
    """Strict positive-overlap matching; ambiguous splits/merges are never accepted.
    Scenario-boundary endpoints are censored (not true rise/set measurements).
    """
    start, end = utc(manifest['start_utc']), utc(manifest['end_utc'])
    expected = {c['case_id'] for c in manifest['cases']}
    if set(predicted) != expected or set(reference) != expected:
        raise ValueError('Both reports must include every case.')
    rows, aos, los, full_aos, full_los = [], [], [], [], []
    missed = extra = ambiguous = boundary_mismatch = full_count = matched = 0
    full_ids, full_masks = set(), set()
    for c in manifest['cases']:
        cid = c['case_id']; ps, rs = predicted[cid], reference[cid]
        # Inputs are validated by read_windows. No nearest-neighbour matching across gaps.
        pe = [[j for j, r in enumerate(rs) if max(p.start, r.start) < min(p.end, r.end)] for p in ps]
        re = [[i for i, js in enumerate(pe) if j in js] for j in range(len(rs))]
        def row(status, p=None, r=None, da=None, dl=None, full=False):
            rows.append(dict(case_id=cid, satellite_id=c['satellite_id'], mask_deg=c['mask_deg'], status=status,
                predicted_start=iso(p.start) if p else '', predicted_end=iso(p.end) if p else '',
                reference_start=iso(r.start) if r else '', reference_end=iso(r.end) if r else '',
                aos_error_s=da, los_error_s=dl, full_pass=full))
        for i, p in enumerate(ps):
            js = pe[i]
            if not js:
                extra += 1; row('EXTRA', p=p); continue
            if len(js) != 1 or len(re[js[0]]) != 1:
                ambiguous += 1; row('AMBIGUOUS_PREDICTED', p=p); continue
            r = rs[js[0]]
            matched += 1
            ac, bc = p.start == start, r.start == start
            dc, ec = p.end == end, r.end == end
            mismatch = ac != bc or dc != ec
            boundary_mismatch += int(mismatch)
            da = None if ac or bc else (p.start-r.start).total_seconds()
            dl = None if dc or ec else (p.end-r.end).total_seconds()
            if da is not None: aos.append(da)
            if dl is not None: los.append(dl)
            full = not (ac or bc or dc or ec)
            if full:
                full_count += 1; full_ids.add(c['satellite_id']); full_masks.add(c['mask_deg'])
                full_aos.append(da); full_los.append(dl)
            row('BOUNDARY_MISMATCH' if mismatch else 'MATCHED', p, r, da, dl, full)
        for j, r in enumerate(rs):
            if not re[j]:
                missed += 1; row('MISSED', r=r)
            elif len(re[j]) != 1 or len(pe[re[j][0]]) != 1:
                ambiguous += 1; row('AMBIGUOUS_REFERENCE', r=r)
    within = all(abs(e) <= 30 for e in aos+los) and bool(aos and los)
    counts_ok = missed == extra == ambiguous == boundary_mismatch == 0
    sufficient = full_count >= 30 and len(full_ids) >= 10 and len(full_masks) >= 2
    if provider == 'SELF_CHECK':
        status = 'SELF_CHECK_OK' if counts_ok and within else 'SELF_CHECK_FAIL'
    elif not counts_ok or not within:
        status = 'FAIL'
    elif not sufficient:
        status = 'INSUFFICIENT_SAMPLE'
    elif manifest['dataset_kind'] == 'synthetic_fixture':
        status = 'SYNTHETIC_COMPARISON_PASS'
    else:
        status = 'PASS_ON_SUBMITTED_REFERENCE'
    report = dict(provider=provider, dataset_kind=manifest['dataset_kind'], status=status,
                  case_count=len(expected), predicted_windows=sum(map(len,predicted.values())),
                  reference_windows=sum(map(len,reference.values())), matched=matched, missed=missed,
                  extra=extra, ambiguous_rows=ambiguous, boundary_mismatches=boundary_mismatch,
                  full_matched_passes=full_count, satellites_with_full_matches=len(full_ids),
                  masks_with_full_matches=len(full_masks), sample_requirement_met=sufficient,
                  threshold_s=30, aos=metrics(aos), los=metrics(los),
                  full_aos=metrics(full_aos), full_los=metrics(full_los),
                  caveat='Agreement with submitted reference only; not observed orbital truth or formal RFP acceptance.')
    return report, rows


def seal(manifest_path, csv_path, meta_path, provider, version, note):
    m = load_manifest(manifest_path)
    read_windows(csv_path, m)
    if provider not in ('STK', 'Orekit') or not version.strip() or not note.strip():
        raise ValueError('External provider, version and provenance note required.')
    write_json(meta_path, dict(provider=provider, version=version, provenance_note=note,
        manifest_sha256=digest(manifest_path), csv_sha256=digest(csv_path), settings_confirmed_by_operator=True))


def verify_seal(manifest_path, csv_path, meta_path):
    meta = read_json(meta_path)
    if (meta.get('provider') not in ('STK','Orekit') or not str(meta.get('version','')).strip()
        or not str(meta.get('provenance_note','')).strip() or meta.get('settings_confirmed_by_operator') is not True
        or meta.get('manifest_sha256') != digest(manifest_path) or meta.get('csv_sha256') != digest(csv_path)):
        raise ValueError('Reference provenance or file hashes do not match.')
    return meta
