"""Offline catalog demo. Explicit --fetch performs one network request."""
import argparse
from pathlib import Path
from catalog import Catalog, read_elements, utc_now
from celestrak import refresh
from demo import ISS, STATION, START, END
from core import OrbitEngine


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',default='data/catalog.sqlite3')
    p.add_argument('--import-file',type=Path)
    p.add_argument('--fetch',type=int,help='Optional single NORAD catalog ID; no automatic retry')
    p.add_argument('--search',default='')
    p.add_argument('--catalog-only',action='store_true',help='Only inspect catalog; no orbit demo.')
    args=p.parse_args(); cat=Catalog(args.db)
    print('ASTRAVIS v0.2 | Orbital Data Catalog')
    if args.import_file:
        print('Imported:',cat.add(read_elements(args.import_file),str(args.import_file)))
    if args.fetch is not None:
        try: print('Downloaded new records:',refresh(cat,args.fetch))
        except Exception as exc: print('Fetch stopped:',exc); return 1
    if not args.import_file and args.fetch is None:
        cat.add([ISS],'Skyfield historical example')
    matches=cat.search(args.search)
    for r in matches:
        print(f'{r.catalog_id} | {r.name} | {r.format} | epoch {r.epoch.isoformat()} | {r.status(utc_now())}')
    print('Matching objects:',len(matches))
    if not matches: print('No matching satellite found in local catalog. Import a file or use Online Data Center.')
    print('Distinct objects:',len(cat.records(latest=True)))
    print('Stored element records:',len(cat.records()))
    print('Database:',Path(args.db).resolve())
    if not args.catalog_only and not args.import_file and args.fetch is None:
        # Use the historical fixture, never a current element set at historical time.
        r=next(r for r in cat.records(25544) if r.source=='Skyfield historical example')
        passes=OrbitEngine(r.element(),STATION).find_passes(START,END,30)
        print('Historical ISS passes:',len(passes))
    return 0

if __name__=='__main__': raise SystemExit(main())
