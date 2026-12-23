"""Civil disaster research: offline geometric access, not an operational link planner."""
from datetime import datetime, timedelta
from pathlib import Path
from math import isfinite
import hashlib
from core import Station, as_utc, validate_interval
from batch import analyze_batch, synthetic_elements
from catalog import read_elements, serialize
from coverage_analysis import SiteResult, from_batch, polygon_grid, summarize_region
from demo import ISS

DISCLAIMER = ('Civilian research / geometric line of sight only. No link budget, service authorization, '
              'terrain, building obstruction, device compatibility or rescue guarantee. Not independent validation.')


def inputs(mode, count, file=None, start=None, days=1):
    if not isinstance(count, int) or not 1 <= count <= 100 or not isinstance(days, int) or not 1 <= days <= 7:
        raise ValueError('Count 1–100; duration 1–7 days.')
    if mode == 'synthetic':
        if file or start: raise ValueError('Synthetic mode uses the fixed historical epoch. Clear file and start.')
        elements = synthetic_elements(count); start = ISS.epoch; source = 'fictional historical fixture'; digest = None
    elif mode == 'local_file':
        if not file or not start: raise ValueError('Local-file mode requires a file and an explicit timezone-aware start.')
        file = Path(file); raw = file.read_bytes(); digest = hashlib.sha256(raw).hexdigest()
        elements = read_elements(file)
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest: raise ValueError('Input changed while reading.')
        start = as_utc(datetime.fromisoformat(start)) if isinstance(start,str) else as_utc(start)
        source = str(file.resolve())
    else: raise ValueError('Choose synthetic or local_file.')
    end = start+timedelta(days=days)
    if len(elements)!=count or len({serialize(e)[0] for e in elements})!=count: raise ValueError('Select exactly count unique element sets.')
    if any(max(abs(start-e.epoch),abs(end-e.epoch))>timedelta(days=7) for e in elements):
        raise ValueError('Seven-day element age guard exceeded during interval. Choose compatible elements/time.')
    provenance = [dict(id=serialize(e)[0],name=e.name,epoch=e.epoch.isoformat(),format=serialize(e)[1],
                       element_sha256=hashlib.sha256(serialize(e)[2].encode()).hexdigest()) for e in elements]
    return elements,start,end,dict(data_kind=mode,source=source,input_sha256=digest,satellites=provenance)


def scenario(lat,lon,span,grid,height=0):
    """Hypothetical sites and sampled rectangle, not real rescue facilities."""
    if not all(isfinite(x) for x in (lat,lon,span,height)) or not .01<=span<=2 or not -500<=height<=10000:
        raise ValueError('Half span .01–2 degrees; ellipsoidal height −500..10000 m.')
    if not isinstance(grid,int) or not 1<=grid<=5: raise ValueError('Grid side 1–5.')
    south,north,west,east=lat-span,lat+span,lon-span,lon+span
    if not -89<south<north<89 or not -180<=west<east<=180: raise ValueError('Non-polar, non-dateline rectangle required.')
    sites={'Sample A':Station(lat,lon,height), 'Sample B':Station(lat+span*.5,lon-span*.5,height),
           'Sample C':Station(lat-span*.5,lon+span*.5,height)}
    points=polygon_grid([(south,west),(south,east),(north,east),(north,west)],grid,grid,height)
    return sites,points


def analyze(elements,sites,points,start,end,mask,*,batch_runner=analyze_batch,progress=None):
    """Reuses exact event-window engine; cache identical stations, no silent fallback."""
    start,end=validate_interval(start,end); elements=tuple(elements); points=tuple(points)
    if not 0<=mask<90 or not isfinite(mask): raise ValueError('Elevation mask [0,90).')
    if not sites or not points: raise ValueError('At least one site and cell required.')
    cache={}; total=len(set(sites.values())|{p.station for p in points})
    def evaluate(name,station):
        if station not in cache:
            batch=batch_runner(elements,station,start,end,mask)
            if any(s.age_warning for s in batch.satellites): raise ValueError('Stale elements in analysis.')
            cache[station]=(batch,from_batch(batch,start,end))
            if progress: progress(len(cache),total)
        batch,coverage=cache[station]
        return SiteResult(name,station,coverage,0),batch
    named=[evaluate(n,s) for n,s in sites.items()]
    samples=[evaluate(f'P{i+1:03d}',p.station)[0] for i,p in enumerate(points)]
    return named,summarize_region(points,samples,start,end)
