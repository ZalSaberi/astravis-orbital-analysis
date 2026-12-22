"""Local GP element catalog: TLE and CelesTrak-style OMM CSV/JSON.
All stored timestamps are UTC. No network activity occurs on import.
"""
import csv
import hashlib
import io
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import isfinite
from pathlib import Path
from core import TLE, as_utc

UTC = timezone.utc


def stamp(t):
    return as_utc(t).isoformat(timespec='microseconds')


def utc_now():
    return datetime.now(UTC)


@dataclass(frozen=True)
class OMM:
    """Validated subset of Earth/TEME/UTC/SGP4 mean elements."""
    fields: dict

    def __post_init__(self):
        f = {str(k): str(v).strip() if v is not None else ''
             for k, v in self.fields.items()}
        try:
            for k, expected in {'CENTER_NAME':'EARTH', 'REF_FRAME':'TEME',
                                'TIME_SYSTEM':'UTC', 'MEAN_ELEMENT_THEORY':'SGP4'}.items():
                if f.get(k, expected).upper() != expected:
                    raise ValueError(f'Unsupported {k}')
                f[k] = expected
            n = int(f['NORAD_CAT_ID'])
            if not 1 <= n <= 999999999:
                raise ValueError('Catalog ID out of range')
            f['NORAD_CAT_ID'] = str(n)
            f['OBJECT_NAME'] = f.get('OBJECT_NAME') or f'NORAD {n}'
            f.setdefault('OBJECT_ID', '')
            t = datetime.fromisoformat(f['EPOCH'].replace('Z', '+00:00'))
            if t.utcoffset() not in (None, timedelta(0)):
                raise ValueError('OMM epoch must be UTC')
            t = t.replace(tzinfo=UTC)
            f['EPOCH'] = t.replace(tzinfo=None).isoformat(timespec='microseconds')
            bounds = {'INCLINATION':(0,180), 'RA_OF_ASC_NODE':(0,360),
                      'ARG_OF_PERICENTER':(0,360), 'MEAN_ANOMALY':(0,360),
                      'ECCENTRICITY':(0,1), 'MEAN_MOTION':(0,float('inf'))}
            for k in (*bounds, 'BSTAR','MEAN_MOTION_DOT','MEAN_MOTION_DDOT'):
                v = float(f[k])
                if not isfinite(v):
                    raise ValueError(f'Non-finite {k}')
                if k in bounds:
                    low, high = bounds[k]
                    if not low <= v <= high or (k != 'INCLINATION' and v == high) or (k == 'MEAN_MOTION' and v == 0):
                        raise ValueError(f'Out of range {k}')
                f[k] = str(v)
            for k in ('EPHEMERIS_TYPE','ELEMENT_SET_NO','REV_AT_EPOCH'):
                v = int(f[k]); f[k] = str(v)
                if v < 0: raise ValueError(f'Negative {k}')
            if f['EPHEMERIS_TYPE'] != '0':
                raise ValueError('Only GP ephemeris type 0 supported')
            if f['CLASSIFICATION_TYPE'] not in ('U','C','S'):
                raise ValueError('Invalid classification')
        except (KeyError, ValueError, TypeError, OverflowError) as exc:
            raise ValueError(f'Invalid OMM: {exc}') from exc
        # Immutable-by-interface copy, avoiding mutations of original input.
        from types import MappingProxyType
        object.__setattr__(self, 'fields', MappingProxyType(f))

    @property
    def name(self): return self.fields['OBJECT_NAME']

    @property
    def catalog_id(self): return int(self.fields['NORAD_CAT_ID'])

    @property
    def epoch(self): return datetime.fromisoformat(self.fields['EPOCH']).replace(tzinfo=UTC)

    def to_satellite(self, ts):
        from skyfield.api import EarthSatellite
        return EarthSatellite.from_omm(ts, dict(self.fields))


def parse_tle(text):
    lines = [line.rstrip('\r') for line in text.splitlines() if line.strip()]
    result = []
    i = 0
    while i < len(lines):
        if lines[i].startswith('1 '):
            name = 'NORAD ' + lines[i][2:7]
        else:
            name = lines[i].removeprefix('0 ').strip(); i += 1
        if i+1 >= len(lines): raise ValueError('Incomplete TLE pair')
        result.append(TLE(name, lines[i], lines[i+1])); i += 2
    if not result: raise ValueError('No TLE records')
    return result


def parse_omm(text, fmt):
    if fmt == 'csv':
        reader = csv.DictReader(io.StringIO(text.lstrip('\ufeff')), strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError('Invalid CSV header')
        rows = list(reader)
    elif fmt == 'json':
        rows = json.loads(text.lstrip('\ufeff'))
    else: raise ValueError('Use csv or json')
    if not isinstance(rows, list) or not rows:
        raise ValueError('Expected non-empty OMM record list')
    result = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or None in row or any(v is None for v in row.values() if fmt == 'csv'):
            raise ValueError(f'Invalid record {i}')
        try: result.append(OMM(row))
        except ValueError as exc: raise ValueError(f'Record {i}: {exc}') from exc
    return result


def read_elements(path):
    path = Path(path); text = path.read_text(encoding='utf-8-sig')
    fmt = path.suffix.lower().lstrip('.')
    if fmt in ('tle','txt','2le','3le'): return parse_tle(text)
    return parse_omm(text, fmt)


def serialize(element):
    if isinstance(element, TLE):
        return int(element.line1[2:7]), 'TLE', json.dumps({'name':element.name,'line1':element.line1,'line2':element.line2}, sort_keys=True)
    if isinstance(element, OMM):
        return element.catalog_id, 'OMM', json.dumps(dict(element.fields), sort_keys=True)
    raise TypeError('Expected TLE or OMM')


@dataclass(frozen=True)
class Record:
    catalog_id: int
    name: str
    epoch: datetime
    received_at: datetime
    source: str
    format: str
    payload: str

    def element(self):
        fields = json.loads(self.payload)
        return TLE(**fields) if self.format == 'TLE' else OMM(fields)

    def age_days(self, when):
        return (as_utc(when)-self.epoch).total_seconds()/86400

    def status(self, when, limit_days=7):
        if not isfinite(limit_days) or limit_days <= 0: raise ValueError('Invalid age limit')
        return 'AGE_WARNING' if abs(self.age_days(when)) > limit_days else 'WITHIN_AGE_LIMIT'


class Catalog:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS elements (
                digest TEXT PRIMARY KEY, catalog_id INTEGER NOT NULL,
                name TEXT NOT NULL, epoch TEXT NOT NULL, received_at TEXT NOT NULL,
                source TEXT NOT NULL, format TEXT NOT NULL, payload TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS ix_elements ON elements(catalog_id,epoch);
                CREATE TABLE IF NOT EXISTS fetch_log (
                key TEXT PRIMARY KEY, attempted_at TEXT NOT NULL, result TEXT NOT NULL);
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db: yield db
        finally: db.close()

    def add(self, elements, source, received_at=None):
        if not source.strip(): raise ValueError('Source required')
        received = stamp(received_at or utc_now())
        rows = []
        for el in elements:
            cid, fmt, payload = serialize(el)
            digest = hashlib.sha256((fmt+'\0'+payload+'\0'+source).encode()).hexdigest()
            rows.append((digest,cid,el.name,stamp(el.epoch),received,source,fmt,payload))
        with self.connect() as db:
            return db.executemany('INSERT OR IGNORE INTO elements VALUES (?,?,?,?,?,?,?,?)', rows).rowcount

    def records(self, catalog_id=None, latest=False):
        columns = 'catalog_id,name,epoch,received_at,source,format,payload'
        sql = f'SELECT {columns} FROM elements'
        params = ()
        if catalog_id is not None: sql += ' WHERE catalog_id=?'; params = (catalog_id,)
        sql += ' ORDER BY catalog_id,epoch DESC,received_at DESC,format,digest'
        with self.connect() as db: rows = db.execute(sql,params).fetchall()
        result=[]; seen=set()
        for cid,name,epoch,received,source,fmt,payload in rows:
            if latest and cid in seen: continue
            seen.add(cid)
            result.append(Record(cid,name,datetime.fromisoformat(epoch),datetime.fromisoformat(received),source,fmt,payload))
        return result

    def search(self, text):
        q = text.strip().casefold()
        return [r for r in self.records(latest=True) if q in r.name.casefold() or q in str(r.catalog_id)]
