"""Offline catalog quality inspection and explicit public GP sync CLI."""
import argparse
import json
import hashlib
from datetime import timedelta
from pathlib import Path
from catalog import Catalog, OMM, utc_now
from celestrak import GROUPS, fetch_status, acknowledge_failure, refresh_group, refresh

MU=398600.4418
R=6378.137


def orbit_summary(record, when=None):
    when=when or utc_now(); e=record.element()
    if isinstance(e,OMM): n=float(e.fields['MEAN_MOTION']); ecc=float(e.fields['ECCENTRICITY'])
    else: n=float(e.line2[52:63]); ecc=float('0.'+e.line2[26:33].strip())
    a=(MU/(n*2*3.141592653589793/86400)**2)**(1/3)
    perigee=a*(1-ecc)-R; apogee=a*(1+ecc)-R
    leo=0<=perigee<=apogee<=2000
    age=record.age_days(when)
    return dict(id=record.catalog_id,name=record.name,format=record.format,epoch=record.epoch.isoformat(),
                received=record.received_at.isoformat(),source=record.source,age_days=age,
                fresh=abs(age)<=7,leo_proxy=leo,perigee_km=perigee,apogee_km=apogee)


def inventory(catalog, when=None):
    when=when or utc_now(); rows=[orbit_summary(r,when) for r in catalog.records(latest=True)]
    return dict(as_of=when.isoformat(),objects=len(rows),records=len(catalog.records()),fresh=sum(r['fresh'] for r in rows),
                fresh_leo=sum(r['fresh'] and r['leo_proxy'] for r in rows),fetch=fetch_status(catalog,when),satellites=rows)


def export_omm(catalog, ids, path, *, now=None, days=1):
    """Explicitly selected OMMs only; reject stale and non-LEO records over entire analysis interval."""
    now=now or utc_now()
    if not 1<=days<=7: raise ValueError('Duration must be 1–7 days.')
    if not 1<=len(ids)<=100 or len(set(ids))!=len(ids): raise ValueError('Select 1–100 unique IDs.')
    latest={r.catalog_id:r for r in catalog.records(latest=True)}; rows=[]; provenance=[]
    for cid in ids:
        r=latest.get(cid)
        if r is None: raise ValueError(f'{cid}: not in catalog')
        if r.format!='OMM': raise ValueError(f'{cid}: export requires OMM; import a current CSV/JSON.')
        if not orbit_summary(r,now)['leo_proxy']: raise ValueError(f'{cid}: outside approximate LEO filter')
        if max(abs(r.age_days(now)),abs(r.age_days(now+timedelta(days=days))))>7: raise ValueError(f'{cid}: seven-day age guard exceeded during interval')
        rows.append(dict(r.element().fields)); provenance.append(dict(id=cid,epoch=r.epoch.isoformat(),source=r.source,received_at=r.received_at.isoformat()))
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp'); temp.write_text(json.dumps(rows,indent=2),encoding='utf-8')
    meta=path.with_suffix('.meta.json'); meta_tmp=meta.with_suffix('.tmp')
    meta_tmp.write_text(json.dumps(dict(data_kind='selected_local_omm',start_utc=now.isoformat(),end_utc=(now+timedelta(days=days)).isoformat(),file_sha256=hashlib.sha256(temp.read_bytes()).hexdigest(),records=provenance),indent=2),encoding='utf-8')
    temp.replace(path); meta_tmp.replace(meta)
    return len(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='data/catalog.sqlite3')
    s=p.add_subparsers(dest='action',required=True)
    s.add_parser('status');s.add_parser('inventory')
    r=s.add_parser('recover');r.add_argument('--confirm-stopped',action='store_true')
    g=s.add_parser('sync-group');g.add_argument('group',choices=GROUPS)
    i=s.add_parser('sync-id');i.add_argument('id',type=int)
    e=s.add_parser('export');e.add_argument('--ids',type=int,nargs='+',required=True);e.add_argument('--days',type=int,default=1);e.add_argument('--output',default='output/catalog/selected_omm.json')
    a=p.parse_args(); cat=Catalog(a.db)
    try:
        if a.action=='status': result=fetch_status(cat)
        elif a.action=='inventory': result=inventory(cat)
        elif a.action=='recover': result=acknowledge_failure(cat,confirmed=a.confirm_stopped)
        elif a.action=='sync-group': result=dict(new_records=refresh_group(cat,a.group),status=fetch_status(cat))
        elif a.action=='sync-id': result=dict(new_records=refresh(cat,a.id),status=fetch_status(cat))
        else: result=dict(exported=export_omm(cat,a.ids,a.output,days=a.days),path=a.output)
        print(json.dumps(result,indent=2),flush=True);return 0
    except Exception as exc:
        print(f'{type(exc).__name__}: {exc}',flush=True);return 1

if __name__=='__main__': raise SystemExit(main())
