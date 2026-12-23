"""Reproducible, offline civil emergency geometric-access research case."""
import argparse, csv, json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from emergency import DISCLAIMER, inputs, scenario, analyze
from coverage_demo import metrics, write_heatmap

FILES=('emergency_report.json','emergency_sites.csv','emergency_region.csv',
       'emergency_windows.csv','emergency_gaps.csv','emergency_counts.csv','emergency_passes.csv','emergency_heatmap.svg')


def csv_out(path, fields, rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)


def generate(*,mode='synthetic',count=12,days=1,lat=36.3,lon=59.6,span=.25,grid=3,height=0,mask=10.,file=None,start=None,output, batch_runner=None, progress=None):
    out=Path(output)
    if any((out/name).exists() for name in FILES): raise ValueError('Output already contains a research case; choose a new directory.')
    elements,start,end,provenance=inputs(mode,count,file,start,days)
    sites,points=scenario(lat,lon,span,grid,height)
    t=perf_counter(); kwargs={'progress':progress}
    if batch_runner is not None: kwargs['batch_runner']=batch_runner
    named,region=analyze(elements,sites,points,start,end,mask,**kwargs)
    site_rows=[dict(metrics(s),height_m=s.station.height_m,first_access_utc=s.coverage.windows[0].start.isoformat() if s.coverage.windows else None) for s,_ in named]
    cell_rows=[dict(metrics(s),south=p.bounds[0],west=p.bounds[1],north=p.bounds[2],east=p.bounds[3],weight=p.weight) for p,s in zip(points,region.sites)]
    report=dict(schema=1,scenario='Hypothetical civilian disaster research',formal_acceptance=False,disclaimer=DISCLAIMER,
                start_utc=start.isoformat(),end_utc=end.isoformat(),threshold_deg=mask,center_latitude_deg=lat,center_longitude_deg=lon,
                half_span_deg=span,grid_side=grid,height_m=height,site_count=len(named),sample_count=len(points),satellite_count=count,
                weighted_mean_percent=region.weighted_mean_percent,all_samples_percent=region.all_samples_percent,
                sites=site_rows,elapsed_seconds=perf_counter()-t,**provenance)
    out.mkdir(parents=True,exist_ok=True)
    # Report is written last; GUI additionally seals all outputs in its run manifest.
    csv_out(out/FILES[1],list(site_rows[0]),site_rows)
    csv_out(out/FILES[2],list(cell_rows[0]),cell_rows)
    cols=['site','start_utc','end_utc','duration_s']
    def interval_rows(attr):
        for s,_ in named:
            for w in getattr(s.coverage,attr): yield dict(site=s.name,start_utc=w.start.isoformat(),end_utc=w.end.isoformat(),duration_s=w.duration_s)
    csv_out(out/FILES[3],cols,interval_rows('windows'));csv_out(out/FILES[4],cols,interval_rows('gaps'))
    csv_out(out/FILES[5],cols+['visible_count'],(dict(site=s.name,start_utc=w.start.isoformat(),end_utc=w.end.isoformat(),duration_s=w.duration_s,visible_count=w.count) for s,_ in named for w in s.coverage.timeline))
    csv_out(out/FILES[6],cols+['catalog_id','name','peak_elevation_deg','peak_time_utc','clipped_start','clipped_end'],(dict(site=s.name,start_utc=p.window.start.isoformat(),end_utc=p.window.end.isoformat(),duration_s=p.window.duration_s,catalog_id=sat.catalog_id,name=sat.name,peak_elevation_deg=p.peak_elevation_deg,peak_time_utc=p.peak_time.isoformat(),clipped_start=p.window.clipped_start,clipped_end=p.window.clipped_end) for s,b in named for sat in b.satellites for p in sat.passes))
    write_heatmap(out/FILES[7],region,mode)
    (out/FILES[0]).write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('synthetic','local_file'),default='synthetic');p.add_argument('--count',type=int,default=12);p.add_argument('--days',type=int,default=1)
    for key,value in [('lat',36.3),('lon',59.6),('span',.25),('height',0.),('mask',10.)]:p.add_argument('--'+key,type=float,default=value)
    p.add_argument('--grid',type=int,default=3);p.add_argument('--file');p.add_argument('--start');p.add_argument('--output',type=Path)
    a=vars(p.parse_args());a['output']=a['output'] or Path('output/emergency')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    try:
        report=generate(**a,progress=lambda i,n:print(f'Analyzed {i}/{n} sites and cells',flush=True))
    except (ValueError,OSError,RuntimeError) as exc: p.exit(1,f'{type(exc).__name__}: {exc}\n')
    print(f"EMERGENCY_OK | {report['data_kind']} | {report['satellite_count']} satellites | {report['sample_count']} cells | weighted geometry {report['weighted_mean_percent']:.3f}%",flush=True)
    print(DISCLAIMER);print('Reports:',a['output'].resolve());return 0

if __name__=='__main__':raise SystemExit(main())
