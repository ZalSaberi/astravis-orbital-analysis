"""One explicit, cooldown-aware acquisition of the public phase-15 dataset."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--confirm-stopped',action='store_true',help='Confirm previous failed request reviewed and all download processes stopped.')
    args=p.parse_args()
    from catalog import Catalog
    from celestrak import fetch_status, acknowledge_failure, refresh_group, download
    from phase15 import SOURCE, prepare, verify
    from validation import utc
    from core import Station
    source=Path('data/phase15-source.csv'); meta=Path('data/phase15-source.meta.json'); folder=Path('output/phase15')
    if (folder/'dataset_provenance.json').is_file():
        verify(folder);print('DATASET_VERIFIED | Existing frozen dataset reused.');return
    if folder.exists():raise ValueError('Incomplete frozen folder exists; preserve for review before preparing a new dataset.')
    if source.exists()!=meta.exists():raise ValueError('Source/metadata pair incomplete; preserve both for review.')
    source.parent.mkdir(parents=True,exist_ok=True)
    if not source.exists():
        cat=Catalog('data/catalog.sqlite3');status=fetch_status(cat)
        print(json.dumps(status,indent=2),flush=True)
        if status['wait_seconds']>0:raise ValueError(f"Cooldown: {status['wait_seconds']/60:.1f} minutes remaining; no request sent.")
        if status['requires_review']:
            if not args.confirm_stopped:raise ValueError('Review failed request and confirm stopped before retrying.')
            acknowledge_failure(cat,confirmed=True)
        captured={}
        def fetch(url):
            if url!=SOURCE:raise ValueError('Unexpected URL')
            text=download(url);captured.update(data=text.encode('utf-8'),time=datetime.now(timezone.utc).isoformat());return text
        print('Downloading official published GP data once...',flush=True)
        count=refresh_group(cat,'amateur',fetch=fetch)
        data=captured['data']; m=dict(source_url=SOURCE,acquired_utc=captured['time'],sha256=hashlib.sha256(data).hexdigest(),catalog_new_records=count)
        st=source.with_suffix('.csv.tmp'); mt=meta.with_suffix('.json.tmp')
        st.write_bytes(data);mt.write_text(json.dumps(m,indent=2),encoding='utf-8');st.replace(source);mt.replace(meta)
        print('DOWNLOAD_OK | New records:',count,flush=True)
    m=json.loads(meta.read_text(encoding='utf-8-sig'))
    if m['source_url']!=SOURCE or hashlib.sha256(source.read_bytes()).hexdigest()!=m['sha256']:raise ValueError('Source metadata mismatch; no preparation performed.')
    print('SOURCE_VERIFIED',flush=True)
    prepare(source,folder,m['source_url'],utc(m['acquired_utc']),None,Station(36.3,59.6,0.))
    verify(folder);print('DATASET_VERIFIED')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,RuntimeError,ImportError,KeyError) as e:raise SystemExit(f'{type(e).__name__}: {e}')
