"""Fixed offline historical classroom sensitivity experiment, fictional satellites."""
import argparse
import csv
import json
from datetime import timedelta
from pathlib import Path
from time import perf_counter
from demo import ISS, STATION
from sensitivity import run_experiment, observation_row, DEFAULT_LEVELS


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hours', type=int, choices=(6,12,24), default=24)
    parser.add_argument('--factor', choices=('all',*DEFAULT_LEVELS), default='all')
    args=parser.parse_args()
    start=ISS.epoch
    end=start+timedelta(hours=args.hours)
    levels=None if args.factor=='all' else {args.factor:DEFAULT_LEVELS[args.factor]}
    t=perf_counter()
    observations=run_experiment(STATION,start,end,levels=levels)
    elapsed=perf_counter()-t
    rows=[observation_row(o) for o in observations]
    print('ASTRAVIS v0.7 | Fictional historical sensitivity experiment (UTC)')
    print('Case | factor value | coverage % | delta pp | max gap s | passes')
    for o in observations:
        print(f'{o.case} | {o.value if o.value is not None else "-"} | {o.coverage_percent:.3f} | {o.delta_coverage_pp:+.3f} | {o.max_gap_s:.3f} | {o.pass_count}')
    print(f'Cases: {len(rows)} | elapsed: {elapsed:.3f} s | Geometry only.')
    out=Path('output'); out.mkdir(exist_ok=True)
    stem=f'sensitivity_{args.factor}_{args.hours}h'
    with (out/f'{stem}.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    report=dict(data_kind='fictional', start_utc=start.isoformat(),end_utc=end.isoformat(),
                station=dict(latitude_deg=STATION.latitude_deg,longitude_deg=STATION.longitude_deg,height_m=STATION.height_m),
                method='one factor at a time; approximate circular SGP4 mean elements',
                elapsed_s=elapsed,formal_acceptance=False,observations=rows)
    (out/f'{stem}.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(f'Reports: {out/stem}.csv, {out/stem}.json')

if __name__=='__main__': main()
