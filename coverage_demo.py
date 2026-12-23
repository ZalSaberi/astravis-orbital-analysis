"""Offline synthetic or explicit local-element coverage with CSV/SVG exports."""
import argparse
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path
from time import perf_counter
from batch import synthetic_elements
from core import Station, as_utc
from catalog import read_elements, serialize
import hashlib
from demo import ISS, STATION
from coverage_analysis import compare_sites, polygon_grid, analyze_region


def metrics(site):
    c=site.coverage
    return dict(name=site.name,latitude_deg=site.station.latitude_deg,
                longitude_deg=site.station.longitude_deg,coverage_percent=c.coverage_percent,
                covered_s=c.covered_s,pass_count=c.pass_count,mean_pass_s=c.mean_pass_s,
                gap_count=len(c.gaps),max_gap_s=c.max_gap_s,mean_gap_s=c.mean_gap_s,
                first_access_wait_s=c.first_access_wait_s,max_visible=c.max_visible,
                mean_visible=c.mean_visible,at_least_two_percent=c.at_least_percent(2),
                age_warnings=site.age_warnings)


def write_csv(path, rows):
    rows=list(rows)
    if not rows:
        raise ValueError('CSV requires at least one row.')
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def write_heatmap(path, region, data_kind="synthetic"):
    """Static SVG, no map tiles or external dependencies; approximate sampled cells."""
    south=min(p.bounds[0] for p in region.points); west=min(p.bounds[1] for p in region.points)
    north=max(p.bounds[2] for p in region.points); east=max(p.bounds[3] for p in region.points)
    x=lambda lon: 65+(lon-west)/(east-west)*520
    y=lambda lat: 75+(north-lat)/(north-south)*320
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="650" height="470" viewBox="0 0 650 470">',
           '<rect width="650" height="470" fill="#f8fafc"/>',
           '<g font-family="Arial,sans-serif" fill="#172b42">',
           f'<text x="25" y="30" font-size="20" font-weight="bold">ASTRAVIS | {data_kind} regional coverage</text>',
           '<text x="25" y="53" font-size="12">Sampled cells, not a continuous coverage or communication guarantee</text>']
    for p,s in zip(region.points,region.sites):
        a,b,c,d=p.bounds; value=s.coverage.coverage_percent
        hue=round(120*value/100)
        parts.append(f'<rect x="{x(b):.3f}" y="{y(c):.3f}" width="{x(d)-x(b):.3f}" height="{y(a)-y(c):.3f}" fill="hsl({hue},55%,77%)" stroke="white"/>')
        parts.append(f'<text x="{(x(b)+x(d))/2:.3f}" y="{(y(a)+y(c))/2:.3f}" text-anchor="middle" font-size="10">{value:.1f}%</text>')
    parts.extend([f'<text x="65" y="415" font-size="12">Longitude: {west:.3f} to {east:.3f} deg</text>',
                  f'<text x="65" y="435" font-size="12">Latitude: {south:.3f} to {north:.3f} deg | red 0%, green 100%</text>',
                  '</g></svg>'])
    path.write_text('\n'.join(parts),encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--count',type=int,default=10)
    p.add_argument('--rows',type=int,default=4)
    p.add_argument('--cols',type=int,default=4)
    p.add_argument('--south',type=float,default=STATION.latitude_deg-1); p.add_argument('--north',type=float,default=STATION.latitude_deg+1)
    p.add_argument('--west',type=float,default=STATION.longitude_deg-1); p.add_argument('--east',type=float,default=STATION.longitude_deg+1)
    p.add_argument('--file',type=Path); p.add_argument('--start',help='ISO UTC with timezone; required for local file')
    p.add_argument('--days',type=int,choices=range(1,8),default=1); p.add_argument('--threshold',type=float,default=10.)
    a=p.parse_args()
    if not (-89<a.south<a.north<89 and -180<=a.west<a.east<=180 and a.east-a.west<=180): p.error('Invalid non-polar rectangle')
    if not 1<=a.count<=100 or not 1<=a.rows<=10 or not 1<=a.cols<=10 or not 0<=a.threshold<90: p.error('Count 1–100, grid 1–10 per dimension, mask [0,90).')
    if a.file and not a.start: p.error('Local elements require explicit timezone-aware start.')
    if a.start and not a.file: p.error('Explicit start requires local elements; synthetic fixture uses historical epoch.')
    elements=read_elements(a.file) if a.file else synthetic_elements(a.count)
    if len(elements)!=a.count or len({serialize(e)[0] for e in elements})!=len(elements): p.error('File must contain exactly --count unique objects.')
    start=as_utc(datetime.fromisoformat(a.start)) if a.file else ISS.epoch; end=start+timedelta(days=a.days)
    if a.file and any(max(abs(start-e.epoch),abs(end-e.epoch))>timedelta(days=7) for e in elements): p.error('Local elements exceed seven-day age guard during interval.')
    data_kind='local_file' if a.file else 'synthetic'
    t=perf_counter()
    sites=compare_sites(elements,{'Reference A':Station((a.south+a.north)/2,(a.west+a.east)/2),'Reference B':Station(a.south+(a.north-a.south)*.25,a.west+(a.east-a.west)*.25) if a.file else Station(35,-80)},start,end,a.threshold)
    lat,lon=STATION.latitude_deg,STATION.longitude_deg
    points=polygon_grid([(a.south,a.west),(a.south,a.east),(a.north,a.east),(a.north,a.west)],a.rows,a.cols)
    region=analyze_region(elements,points,start,end,a.threshold)
    print(f'ASTRAVIS v0.12 | {data_kind} geometric coverage (UTC)')
    for s in sites:
        c=s.coverage
        print(f'{s.name}: coverage {c.coverage_percent:.3f}% | max gap {c.max_gap_s:.3f} s | max visible {c.max_visible} | >=2 visible {c.at_least_percent(2):.3f}%')
    print(f'Region samples: {len(points)} | weighted mean: {region.weighted_mean_percent:.3f}% | all samples covered simultaneously: {region.all_samples_percent:.3f}%')
    elapsed=perf_counter()-t
    print(f'Elapsed: {elapsed:.3f} s | Geometry only; not communication availability.')
    out=Path('output'); out.mkdir(exist_ok=True)
    write_csv(out/'coverage_sites.csv',map(metrics,sites))
    write_csv(out/'coverage_region.csv',({**metrics(s),'area_weight':p.weight,'south':p.bounds[0],'west':p.bounds[1],'north':p.bounds[2],'east':p.bounds[3]} for p,s in zip(points,region.sites)))
    c=sites[0].coverage
    write_csv(out/'coverage_timeline.csv',(dict(start_utc=s.start.isoformat(),end_utc=s.end.isoformat(),visible_count=s.count) for s in c.timeline))
    # Header-only CSV is valid if no gaps.
    with (out/'coverage_gaps.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['start_utc','end_utc','duration_s']);w.writerows((g.start.isoformat(),g.end.isoformat(),g.duration_s) for g in c.gaps)
    write_heatmap(out/'coverage_heatmap.svg',region,data_kind)
    report=dict(data_kind=data_kind,satellites=a.count,start_utc=start.isoformat(),end_utc=end.isoformat(),threshold_deg=a.threshold,
                source=str(a.file) if a.file else 'synthetic_elements v0.4',satellite_ids=[serialize(e)[0] for e in elements],dataset_sha256=hashlib.sha256(json.dumps([serialize(e) for e in elements]).encode()).hexdigest(),
                grid_rows=a.rows,grid_cols=a.cols,bounds=[a.south,a.west,a.north,a.east],samples=len(points),weighted_mean_percent=region.weighted_mean_percent,
                all_samples_percent=region.all_samples_percent,seconds=elapsed,formal_acceptance=False,sites=list(map(metrics,sites)))
    (out/'coverage_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Reports: output/coverage_*.csv, coverage_heatmap.svg, coverage_report.json')

if __name__=='__main__': main()
