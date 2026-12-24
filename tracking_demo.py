"""Offline/explicit-catalog tracking report generator; no network calls."""
import argparse
from datetime import datetime,timezone
from pathlib import Path
from tracking import generate,load_selection,write_report,parse_time,START

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',choices=['historical','catalog','now'],default='historical');p.add_argument('--ids',nargs='+',type=int,default=[25544]);p.add_argument('--start');p.add_argument('--hours',type=int,choices=[1,2,4,6],default=2);p.add_argument('--db',default='data/catalog.sqlite3');p.add_argument('--output',default='output/tracking/demo');p.add_argument('--lat',type=float,default=40.8939);p.add_argument('--lon',type=float,default=-83.8917);p.add_argument('--height-m',type=float,default=0);p.add_argument('--mask',type=float,default=10);a=p.parse_args()
    if a.mode=='catalog' and not a.start:p.error('--start is required for catalog replay')
    start=parse_time(a.start) if a.start else START if a.mode=='historical' else datetime.now(timezone.utc)
    result=generate(load_selection(a.db,a.ids,a.mode=='historical'),start,a.hours,a.mode,(a.lat,a.lon,a.height_m),a.mask);write_report(result,a.output)
    print(f"TRACK_OK | {len(result['objects'])} objects | {len(result['objects'][0]['rows'])} samples each | {a.mode} | SGP4 estimates",flush=True)
if __name__=='__main__':main()
