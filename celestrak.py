"""Explicit public GP CSV downloads. Persistent global cooldown, no auto retry."""
import gzip
from datetime import datetime, timedelta
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from catalog import parse_omm, stamp, utc_now

BASE = 'https://celestrak.org/NORAD/elements/gp.php'
MAX_BYTES = 16_000_000
COOLDOWN = timedelta(hours=2)
KEY = 'celestrak:gp'
GROUPS = {'stations':'Space stations', 'weather':'Weather', 'education':'Education',
          'amateur':'Amateur radio', 'iridium-NEXT':'Iridium NEXT', 'orbcomm':'Orbcomm',
          'globalstar':'Globalstar'}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def download(url):
    req = Request(url, headers={'User-Agent':'ASTRAVIS/0.12 educational prototype','Accept-Encoding':'gzip'})
    try:
        with build_opener(NoRedirect()).open(req, timeout=15) as response:
            if response.status != 200: raise OSError(f'HTTP {response.status}')
            stream = gzip.GzipFile(fileobj=response) if response.headers.get('Content-Encoding') == 'gzip' else response
            data = stream.read(MAX_BYTES+1)
    except HTTPError as exc:
        # Do not retry or follow redirects, or log response bodies with personal IPs.
        raise OSError(f'CelesTrak HTTP {exc.code}: {exc.reason}. Inspect provider policy before retry.') from exc
    if len(data)>MAX_BYTES: raise ValueError('Response too large')
    return data.decode('utf-8-sig')


def _schema(db):
    db.execute('CREATE TABLE IF NOT EXISTS gp_attempt_details (key TEXT PRIMARY KEY, query TEXT NOT NULL, detail TEXT NOT NULL)')


def fetch_status(catalog, now=None):
    now=now or utc_now()
    with catalog.connect() as db:
        _schema(db)
        row=db.execute('SELECT attempted_at,result FROM fetch_log WHERE key=?',(KEY,)).fetchone()
        detail=db.execute('SELECT query,detail FROM gp_attempt_details WHERE key=?',(KEY,)).fetchone()
    if not row:return dict(state='NEVER',attempted_at=None,wait_seconds=0,query=None,detail=None,requires_review=False)
    remaining=max(0,(COOLDOWN-(now-datetime.fromisoformat(row[0]))).total_seconds())
    return dict(state=row[1],attempted_at=row[0],wait_seconds=remaining,query=detail[0] if detail else None,
                detail=detail[1] if detail else 'Legacy request: no diagnostic recorded.',requires_review=row[1] not in ('OK','REVIEWED'))


def acknowledge_failure(catalog, *, confirmed=False, now=None):
    """Explicit operator acknowledgement after cooldown; never sends a request."""
    if not confirmed: raise ValueError('Confirm all other download processes have stopped and the provider error has been reviewed.')
    now=now or utc_now()
    with catalog.connect() as db:
        db.execute('BEGIN IMMEDIATE'); _schema(db)
        row=db.execute('SELECT attempted_at,result FROM fetch_log WHERE key=?',(KEY,)).fetchone()
        if not row or row[1] not in ('PENDING','FAILED'): raise ValueError('No interrupted or failed request to acknowledge.')
        if now-datetime.fromisoformat(row[0])<COOLDOWN: raise RuntimeError('Two-hour cooldown has not elapsed. No request sent.')
        db.execute('UPDATE fetch_log SET result=? WHERE key=?',('REVIEWED',KEY))
    return fetch_status(catalog,now)


def _refresh(catalog, query, *, catalog_id=None, fetch=download, now=None):
    now=now or utc_now(); timestamp=stamp(now); url=f'{BASE}?{query}&FORMAT=CSV'
    with catalog.connect() as db:
        db.execute('BEGIN IMMEDIATE'); _schema(db)
        row=db.execute('SELECT attempted_at,result FROM fetch_log WHERE key=?',(KEY,)).fetchone()
        if row and row[1] not in ('OK','REVIEWED'):
            raise RuntimeError('Previous fetch failed or was interrupted. Inspect error and acknowledge after cooldown; use local files meanwhile.')
        if row and now-datetime.fromisoformat(row[0])<COOLDOWN:
            raise RuntimeError('Refresh blocked: two-hour local cooldown; use saved catalog.')
        db.execute('INSERT OR REPLACE INTO fetch_log VALUES (?,?,?)',(KEY,timestamp,'PENDING'))
        db.execute('INSERT OR REPLACE INTO gp_attempt_details VALUES (?,?,?)',(KEY,query,'Request started; no completion yet.'))
    try:
        elements=parse_omm(fetch(url),'csv')
        if catalog_id is not None and any(e.catalog_id != catalog_id for e in elements): raise ValueError('Unexpected catalog ID in response')
        count=catalog.add(elements,url,now)
    except Exception as exc:
        with catalog.connect() as db:
            cur=db.execute('UPDATE fetch_log SET result=? WHERE key=? AND attempted_at=? AND result=?',('FAILED',KEY,timestamp,'PENDING'))
            if cur.rowcount: db.execute('UPDATE gp_attempt_details SET detail=? WHERE key=?',(f'{type(exc).__name__}: {exc}'[:600],KEY))
        raise
    with catalog.connect() as db:
        cur=db.execute('UPDATE fetch_log SET result=? WHERE key=? AND attempted_at=? AND result=?',('OK',KEY,timestamp,'PENDING'))
        if cur.rowcount: db.execute('UPDATE gp_attempt_details SET detail=? WHERE key=?',(f'{len(elements)} records received; {count} new.',KEY))
    return count


def refresh(catalog, catalog_id, *, fetch=download, now=None):
    if type(catalog_id) is not int or not 1<=catalog_id<=999999999: raise ValueError('Invalid catalog ID')
    return _refresh(catalog,f'CATNR={catalog_id}',catalog_id=catalog_id,fetch=fetch,now=now)


def refresh_group(catalog, group, *, fetch=download, now=None):
    if group not in GROUPS: raise ValueError('Unsupported public group')
    return _refresh(catalog,f'GROUP={group}',fetch=fetch,now=now)
