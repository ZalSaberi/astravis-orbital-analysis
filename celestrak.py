"""Optional single-object GP CSV fetch with persistent throttling and no retry."""
import gzip
from datetime import datetime, timedelta
from urllib.request import Request, build_opener, HTTPRedirectHandler
from catalog import parse_omm, stamp, utc_now

BASE = 'https://celestrak.org/NORAD/elements/gp.php'
MAX_BYTES = 2_000_000

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def download(url):
    req = Request(url, headers={'User-Agent':'ASTRAVIS/0.2 educational prototype','Accept-Encoding':'gzip'})
    with build_opener(NoRedirect()).open(req, timeout=15) as response:
        if response.status != 200: raise OSError(f'HTTP {response.status}')
        stream = gzip.GzipFile(fileobj=response) if response.headers.get('Content-Encoding') == 'gzip' else response
        data = stream.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES: raise ValueError('Response too large')
    return data.decode('utf-8-sig')


def refresh(catalog, catalog_id, *, fetch=download, now=None):
    """Manual refresh only. Global 2 h cooldown per local database.
    Any failed request stops automatic retry; cached records remain intact.
    """
    if type(catalog_id) is not int or not 1 <= catalog_id <= 999999999:
        raise ValueError('Invalid catalog ID')
    now = now or utc_now(); key='celestrak:gp'; timestamp=stamp(now)
    url=f'{BASE}?CATNR={catalog_id}&FORMAT=CSV'
    with catalog.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT attempted_at,result FROM fetch_log WHERE key=?',(key,)).fetchone()
        if row and row[1] != 'OK':
            raise RuntimeError('Previous fetch failed or was interrupted. Inspect error before any retry; use local files meanwhile.')
        if row and now-datetime.fromisoformat(row[0]) < timedelta(hours=2):
            raise RuntimeError('Refresh blocked: two-hour local cooldown; use saved catalog.')
        db.execute('INSERT OR REPLACE INTO fetch_log VALUES (?,?,?)',(key,timestamp,'PENDING'))
    try:
        elements=parse_omm(fetch(url),'csv')
        if any(e.catalog_id != catalog_id for e in elements): raise ValueError('Unexpected catalog ID in response')
        count=catalog.add(elements,url,now)
    except Exception:
        with catalog.connect() as db: db.execute('UPDATE fetch_log SET result=? WHERE key=?',('FAILED',key))
        raise
    with catalog.connect() as db: db.execute('UPDATE fetch_log SET result=? WHERE key=?',('OK',key))
    return count
