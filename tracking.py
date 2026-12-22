"""Earth-fixed tracking samples and rendering geometry. UTC, km, degrees.
Live means SGP4 estimates, never spacecraft telemetry. Historical fixtures are labelled.
"""
from datetime import datetime, timedelta, timezone
from math import sin, cos, radians, degrees, atan2, asin, acos, sqrt, hypot, isfinite
from pathlib import Path
import json, csv
from core import TLE, as_utc
from catalog import Catalog
from demo import ISS, START
from orbital_analysis import OrbitalAnalysis, sample_times
R=6378.137
MAX_OBJECTS=8
STEP=10


def utc_text(t): return as_utc(t).isoformat()
def parse_time(t): return as_utc(datetime.fromisoformat(t.replace('Z','+00:00')))
def xyz(lon,lat,r=1.):
    a,b=radians(lon),radians(lat)
    return (r*cos(b)*cos(a),r*cos(b)*sin(a),r*sin(b))

def camera(v,lon,lat):
    """Orthographic camera: east, north, toward viewer (Earth-fixed)."""
    a,b=radians(lon),radians(lat); x,y,z=v
    return (-sin(a)*x+cos(a)*y,-sin(b)*cos(a)*x-sin(b)*sin(a)*y+cos(b)*z,cos(b)*cos(a)*x+cos(b)*sin(a)*y+sin(b)*z)

def visible(v):
    x,y,z=v
    return z>=0 or x*x+y*y>=1.0

def split_dateline(points):
    """Do not join across map seam; add interpolated seam endpoints."""
    if not points:return []
    result=[[points[0]]]
    for (a,b),(c,d) in zip(points,points[1:]):
        delta=c-a
        if abs(delta)>180:
            unwrapped=c-360 if delta>0 else c+360
            seam=-180 if delta>0 else 180
            denom=unwrapped-a
            y=b+(d-b)*(seam-a)/denom if denom else b
            result[-1].append((seam,y));result.append([(-seam,y),(c,d)])
        else:result[-1].append((c,d))
    return result

def footprint(lon,lat,height_km,mask_deg=0,steps=96):
    """Approximate spherical geometric visibility boundary, not a radio footprint."""
    if height_km<0 or not 0<=mask_deg<90:raise ValueError('Invalid footprint geometry')
    phi,lam,e=map(radians,(lat,lon,mask_deg));alpha=max(0.,acos(R/(R+height_km)*cos(e))-e)
    pts=[]
    for i in range(steps+1):
        az=2*3.141592653589793*i/steps
        p=asin(max(-1.,min(1.,sin(phi)*cos(alpha)+cos(phi)*sin(alpha)*cos(az))))
        l=lam+atan2(sin(az)*sin(alpha)*cos(phi),cos(alpha)-sin(phi)*sin(p))
        pts.append(((degrees(l)+180)%360-180,degrees(p)))
    return pts

def sample_index(start,when,length,step=STEP):
    elapsed=(as_utc(when)-as_utc(start)).total_seconds()
    i=int(elapsed//step)
    if not 0<=elapsed<=(length-1)*step or not 0<=i<length:raise ValueError('Time outside cached tracking window; regenerate.')
    return i

def load_selection(db, ids, historical):
    if historical:return [(25544,ISS,'Skyfield historical example',None)]
    if not ids or len(ids)>MAX_OBJECTS or len(set(ids))!=len(ids):raise ValueError('Select 1–8 distinct catalog objects.')
    cat=Catalog(db); result=[]
    for cid in ids:
        rows=cat.records(cid,latest=True)
        if not rows:raise ValueError(f'No stored elements for {cid}')
        r=rows[0];result.append((cid,r.element(),r.source,utc_text(r.received_at)))
    return result

def generate(selection,start,hours=2,mode='historical',station=(40.8939,-83.8917,0.),mask=10.):
    start=as_utc(start)
    if hours not in (1,2,4,6):raise ValueError('Choose 1, 2, 4 or 6 hours.')
    if mode not in ('historical','catalog','now'):raise ValueError('Unknown tracking mode.')
    if not 1<=len(selection)<=MAX_OBJECTS:raise ValueError('Select 1–8 objects.')
    lat,lon,height=map(float,station);mask=float(mask)
    if not all(isfinite(x) for x in (lat,lon,height,mask)) or not (-90<=lat<=90 and -180<=lon<=180 and -500<=height<=10000 and 0<=mask<90):raise ValueError('Invalid station or elevation mask.')
    end=start+timedelta(hours=hours)
    times=sample_times(start,end,STEP); objects=[]
    for cid,element,source,received in selection:
        if max(abs((t-element.epoch).total_seconds()) for t in (start,end))/86400>7:
            raise ValueError(f'{cid}: elements exceed seven-day age guard. Import newer data or choose time near epoch.')
    import numpy as np
    from skyfield.api import wgs84
    from skyfield.framelib import itrs
    for cid,element,source,received in selection:
        age=max(abs((t-element.epoch).total_seconds()) for t in (start,end))/86400
        a=OrbitalAnalysis(element); p=a._position(a.ts.from_datetimes(times))
        geo=wgs84.geographic_position_of(p); ecef=p.frame_xyz(itrs).km.T
        observer=wgs84.latlon(lat,lon,elevation_m=height);alt,az,dist=(a.satellite-observer).at(a.ts.from_datetimes(times)).altaz()
        vel=np.linalg.norm(p.velocity.km_per_s,axis=0)
        vals=np.column_stack((geo.longitude.degrees,geo.latitude.degrees,geo.elevation.km,vel,ecef,az.degrees,alt.degrees,dist.km))
        if not np.isfinite(vals).all() or np.any(vals[:,2]<0):raise RuntimeError('Invalid or below-surface propagated position.')
        objects.append(dict(id=cid,name=element.name,epoch=utc_text(element.epoch),source=source,received=received,age_days=age,rows=vals.tolist()))
    return dict(schema=1,mode=mode,start=utc_text(start),end=utc_text(end),step_s=STEP,frame='ITRS',model='SGP4',station=dict(lat=lat,lon=lon,height_m=height,mask=mask),objects=objects)

def write_report(report,folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    start=parse_time(report['start']); step=report['step_s']
    tmp=folder/'track.csv.tmp'
    with tmp.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['catalog_id','time_utc','longitude_deg','latitude_deg','height_wgs84_km','speed_gcrs_km_s','itrs_x_km','itrs_y_km','itrs_z_km','azimuth_deg','elevation_deg','slant_range_km'])
        for obj in report['objects']:
            for i,row in enumerate(obj['rows']):w.writerow([obj['id'],utc_text(start+timedelta(seconds=i*step)),*row])
    tmp.replace(folder/'track.csv')
    tmp=folder/'track.json.tmp';tmp.write_text(json.dumps(report,allow_nan=False),encoding='utf8');tmp.replace(folder/'track.json')
