"""Offline reproducible benchmark. Synthetic data is never a real forecast."""
import argparse
import csv
import hashlib
import json
import platform
from datetime import datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter
from batch import analyze_batch, synthetic_elements
from catalog import read_elements, serialize
from core import Station, as_utc
from demo import ISS, STATION


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--count', type=int, default=50)
    p.add_argument('--days', type=int, choices=range(1,8), default=1)
    p.add_argument('--runs', type=int, default=5)
    p.add_argument('--file', type=Path, help='Local TLE/OMM, exactly --count unique satellites')
    p.add_argument('--start', help='Explicit ISO time with timezone; required for real file')
    p.add_argument('--lat', type=float, default=STATION.latitude_deg)
    p.add_argument('--lon', type=float, default=STATION.longitude_deg)
    p.add_argument('--height-m', type=float, default=STATION.height_m)
    p.add_argument('--threshold', type=float, default=10.0)
    p.add_argument('--skyplot', action='store_true',help='Export one example pass skyplot, outside benchmark timing.')
    a = p.parse_args()
    if not 1 <= a.count <= 100 or not 1 <= a.runs <= 10:
        p.error('Count: 1..100; runs: 1..10.')
    if a.file and not a.start:
        p.error('--file requires --start with explicit timezone.')
    els = read_elements(a.file) if a.file else synthetic_elements(a.count)
    if len(els) != a.count:
        p.error('Local file must contain exactly --count element records.')
    start = as_utc(datetime.fromisoformat(a.start)) if a.start else ISS.epoch
    end = start + timedelta(days=a.days)
    if a.file and any(max(abs(start-e.epoch),abs(end-e.epoch))>timedelta(days=7) for e in els):
        p.error('Local elements exceed seven-day age guard during interval.')
    station = Station(a.lat,a.lon,a.height_m)
    print('ASTRAVIS v0.4 | Batch access benchmark (UTC)')
    print('Data:', 'LOCAL FILE' if a.file else 'SYNTHETIC HISTORICAL FIXTURE (not real satellites)')
    print(f'Satellites: {len(els)} | Days: {a.days} | Runs: {a.runs}')
    times=[]
    first=None
    for i in range(a.runs):
        t=perf_counter()
        result=analyze_batch(els,station,start,end,a.threshold)
        elapsed=perf_counter()-t
        times.append(elapsed)
        if first is None: first=result
        elif result != first: raise RuntimeError('Non-reproducible results across runs.')
        print(f'Run {i+1}: {elapsed:.3f} s | passes: {result.pass_count} | coverage: {result.coverage_percent:.3f}%')
    standard_shape=(a.count==50 and a.days==1 and a.runs==5 and a.threshold==10)
    status=('PASS' if max(times)<=10 else 'FAIL') if standard_shape else 'NOT_APPLICABLE'
    print(f'Median: {median(times):.3f} s | Maximum: {max(times):.3f} s')
    print('10-second timing target (this workload only):',status)
    print('Age warnings:',sum(s.age_warning for s in result.satellites))
    print('Formal RFP acceptance requires a separately agreed reference dataset and PC.')
    out=Path('output'); out.mkdir(exist_ok=True)
    tag=f'batch_{a.count}_{a.days}d'
    digest=hashlib.sha256(json.dumps([serialize(e) for e in els]).encode()).hexdigest()
    report=dict(data_kind='local_file' if a.file else 'synthetic',dataset_sha256=digest,
                source=str(a.file) if a.file else 'synthetic_elements v0.4',
                satellite_ids=[s.catalog_id for s in result.satellites],
                count=a.count,days=a.days,runs=a.runs,start_utc=start.isoformat(),end_utc=end.isoformat(),
                station=vars(station),threshold_deg=a.threshold,seconds=times,max_seconds=max(times),
                median_seconds=median(times),timing_target=status,formal_acceptance=False,
                pass_count=result.pass_count,coverage_percent=result.coverage_percent,
                age_warning_count=sum(s.age_warning for s in result.satellites),
                python=platform.python_version(),os=platform.platform(),cpu=platform.processor(),
                versions={n:version(n) for n in ('skyfield','sgp4','numpy')})
    (out/f'{tag}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with (out/f'{tag}_passes.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['catalog_id','name','start_utc','end_utc','duration_s','peak_time_utc','peak_elevation_deg','clipped_start','clipped_end','age_warning'])
        for s in result.satellites:
            for x in s.passes:
                w.writerow([s.catalog_id,s.name,x.window.start.isoformat(),x.window.end.isoformat(),x.window.duration_s,x.peak_time.isoformat(),x.peak_elevation_deg,x.window.clipped_start,x.window.clipped_end,s.age_warning])
    if a.skyplot:
        from core import TLE,OrbitEngine
        with (out/f'{tag}_skyplot.csv').open('w',newline='',encoding='utf8') as f:
            w=csv.writer(f); w.writerow(['catalog_id','time_utc','azimuth_deg','elevation_deg','range_km'])
            selected=next(((el,sat.passes[0]) for el,sat in zip(els,result.satellites) if sat.passes),None)
            if selected:
                el,ps=selected; eng=OrbitEngine(el,station) if isinstance(el,TLE) else OrbitEngine.from_omm(el,station)
                for i in range(61):
                    t=ps.window.start+(ps.window.end-ps.window.start)*(i/60); look=eng.look(t)
                    w.writerow([serialize(el)[0],t.isoformat(),look.azimuth_deg,look.elevation_deg,look.range_km])
    print('Reports:',out/f'{tag}.json',out/f'{tag}_passes.csv')
    return 2 if status=='FAIL' else 0

if __name__=='__main__': raise SystemExit(main())
