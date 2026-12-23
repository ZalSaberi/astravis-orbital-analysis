"""Prepare, compute, self-check, and compare independent reference reports."""
import argparse
import csv
from datetime import timedelta
from pathlib import Path
from core import TLE, Station
from catalog import read_elements
from batch import synthetic_elements, analyze_batch
from demo import ISS, STATION, START, END
from validation import (make_manifest, load_manifest, write_json, write_windows, read_windows,
                        compare, seal, verify_seal, digest, utc, Interval)


def prepare(folder, elements, station, start, end, kind):
    folder.mkdir(parents=True, exist_ok=True)
    manifest = make_manifest(elements, station, start, end, kind=kind)
    write_json(folder/'manifest.json', manifest)
    # Tab-separated exact inputs, including TLE whitespace, for the optional Java runner.
    with (folder/'orekit_cases.tsv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(('case_id','line1','line2','start_utc','end_utc','lat_deg','lon_deg','height_m','mask_deg'))
        for c in manifest['cases']:
            writer.writerow((c['case_id'],c['line1'],c['line2'],manifest['start_utc'],manifest['end_utc'],
                station.latitude_deg,station.longitude_deg,station.height_m,c['mask_deg']))
    with (folder/'reference_template.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(('case_id','start_utc','end_utc'))
        for c in manifest['cases']: w.writerow((c['case_id'],'REPLACE','REPLACE'))
    unique = {c['satellite_id']:c for c in manifest['cases']}
    (folder/'reference_elements.tle').write_text(''.join(f"{c['name']}\n{c['line1']}\n{c['line2']}\n" for c in unique.values()),encoding='utf-8')
    print(f'Prepared {len(manifest["cases"])} cases | {kind} | {folder}')


def compute(folder):
    m = load_manifest(folder/'manifest.json'); result = {}; peaks=[]
    start, end = utc(m['start_utc']), utc(m['end_utc']); station = Station(**m['station'])
    for mask in sorted({c['mask_deg'] for c in m['cases']}):
        cases = [c for c in m['cases'] if c['mask_deg'] == mask]
        elements = [TLE(c['name'],c['line1'],c['line2']) for c in cases]
        batch = analyze_batch(elements,station,start,end,mask)
        for c,sat in zip(cases,batch.satellites):
            if sat.catalog_id != c['satellite_id']: raise RuntimeError('Unexpected satellite ordering.')
            result[c['case_id']] = [Interval(p.window.start,p.window.end) for p in sat.passes]
            from validation import iso
            peaks.extend((c['case_id'],iso(p.window.start),iso(p.window.end),p.peak_elevation_deg) for p in sat.passes)
    dest=folder/'astravis.csv'; write_windows(dest,result)
    read_windows(dest,m)
    write_json(folder/'astravis.meta.json',dict(manifest_sha256=digest(folder/'manifest.json'),csv_sha256=digest(dest)))
    from scientific_acceptance import PEAK_FIELDS, peak_path, seal_peaks
    with peak_path(dest).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(PEAK_FIELDS); w.writerows(peaks)
    seal_peaks(folder/'manifest.json',dest)
    print(f'ASTRAVIS: {sum(map(len,result.values()))} windows | {dest}')


def write_report(folder, report, rows, prefix):
    write_json(folder/f'{prefix}_report.json',report)
    fields=('case_id','satellite_id','mask_deg','status','predicted_start','predicted_end','reference_start','reference_end','aos_error_s','los_error_s','full_pass')
    with (folder/f'{prefix}_details.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(f'{report["status"]} | matched {report["matched"]} | full {report["full_matched_passes"]} | missed {report["missed"]} | extra {report["extra"]} | ambiguous rows {report["ambiguous_rows"]}')
    print(f'AOS max: {report["aos"]["max_abs_s"]} s | LOS max: {report["los"]["max_abs_s"]} s')
    print(f'Reports: {folder/f"{prefix}_report.json"} / {prefix}_details.csv')


def self_check(folder):
    folder.mkdir(parents=True,exist_ok=True)
    m=make_manifest([ISS],STATION,START,END,masks=(30,))
    cid=m['cases'][0]['case_id']; a=START+timedelta(hours=1); b=a+timedelta(minutes=3)
    p={cid:[Interval(a,b)]}; r={cid:[Interval(a+timedelta(seconds=2),b-timedelta(seconds=3))]}
    report,rows=compare(m,p,r)
    report['provenance']='Hand-constructed artificial windows; no orbital propagation or external software.'
    write_report(folder,report,rows,'self_check')
    if report['status']!='SELF_CHECK_OK': raise SystemExit(1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=Path('output/validation'))
    commands=parser.add_subparsers(dest='command',required=True)
    p=commands.add_parser('prepare'); p.add_argument('--tle-file',type=Path); p.add_argument('--start'); p.add_argument('--end'); p.add_argument('--lat',type=float,default=STATION.latitude_deg); p.add_argument('--lon',type=float,default=STATION.longitude_deg); p.add_argument('--height-m',type=float,default=0)
    commands.add_parser('compute'); commands.add_parser('self-check')
    s=commands.add_parser('seal'); s.add_argument('--reference',type=Path,required=True); s.add_argument('--provider',choices=['STK','Orekit'],required=True); s.add_argument('--version',required=True); s.add_argument('--note',required=True); s.add_argument('--confirmed-settings',action='store_true',required=True)
    c=commands.add_parser('compare'); c.add_argument('--reference',type=Path,required=True)
    args=parser.parse_args(); folder=args.folder
    if args.command=='self-check': self_check(folder)
    elif args.command=='prepare':
        if args.tle_file:
            if not args.start or not args.end: parser.error('Historical TLE requires --start and --end UTC.')
            elements=read_elements(args.tle_file); start,end=utc(args.start),utc(args.end); kind='historical_tle'
        else:
            if args.start or args.end: parser.error('Synthetic fixture has fixed historical dates.')
            elements=synthetic_elements(10); start,end=START,END; kind='synthetic_fixture'
        prepare(folder,elements,Station(args.lat,args.lon,args.height_m),start,end,kind)
    elif args.command=='compute': compute(folder)
    elif args.command=='seal':
        seal(folder/'manifest.json',args.reference,Path(str(args.reference)+'.meta.json'),args.provider,args.version,args.note)
        print('Reference provenance recorded; operator confirmation is not proof of authenticity.')
    else:
        from validation import read_json
        mp=folder/'manifest.json'; pp=folder/'astravis.csv'; m=load_manifest(mp)
        pm=read_json(folder/'astravis.meta.json')
        if pm != dict(manifest_sha256=digest(mp),csv_sha256=digest(pp)): raise ValueError('Recompute ASTRAVIS for this manifest.')
        if args.reference.resolve()==pp.resolve() or digest(args.reference)==digest(pp):
            raise ValueError('The ASTRAVIS output cannot be used as its own external reference.')
        meta=verify_seal(mp,args.reference,Path(str(args.reference)+'.meta.json'))
        report,rows=compare(m,read_windows(pp,m),read_windows(args.reference,m),meta['provider'])
        report['reference_provenance']=meta; report['astravis_csv_sha256']=digest(pp)
        write_report(folder,report,rows,meta['provider'].lower())
        if report['status']=='FAIL': raise SystemExit(1)


if __name__=='__main__': main()
