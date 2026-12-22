"""Geometric coverage of simulated access intervals; no link availability claims.
All interval operations use half-open UTC intervals [start, end).
"""
from dataclasses import dataclass
from datetime import datetime
from math import radians, sin, isfinite, fsum
from core import Station, Window, validate_interval, as_utc
from batch import analyze_batch


@dataclass(frozen=True)
class CountSegment:
    start: datetime
    end: datetime
    count: int

    @property
    def duration_s(self):
        return (self.end - self.start).total_seconds()


@dataclass(frozen=True)
class Coverage:
    timeline: tuple[CountSegment, ...]
    windows: tuple[Window, ...]
    gaps: tuple[Window, ...]
    pass_count: int
    mean_pass_s: float

    @property
    def duration_s(self):
        return sum(s.duration_s for s in self.timeline)

    @property
    def covered_s(self):
        return sum(w.duration_s for w in self.windows)

    @property
    def coverage_percent(self):
        return 100 * self.covered_s / self.duration_s

    @property
    def max_gap_s(self):
        return max((w.duration_s for w in self.gaps), default=0.0)

    @property
    def mean_gap_s(self):
        return sum(w.duration_s for w in self.gaps) / len(self.gaps) if self.gaps else 0.0

    @property
    def first_access_wait_s(self):
        return (self.windows[0].start - self.timeline[0].start).total_seconds() if self.windows else None

    @property
    def max_visible(self):
        return max(s.count for s in self.timeline)

    @property
    def mean_visible(self):
        return sum(s.duration_s * s.count for s in self.timeline) / self.duration_s

    def at_least_percent(self, n):
        if not isinstance(n, int) or n < 1:
            raise ValueError('Required satellite count must be a positive integer.')
        return 100 * sum(s.duration_s for s in self.timeline if s.count >= n) / self.duration_s


def _clip(w, start, end):
    a, b = as_utc(w.start), as_utc(w.end)
    if b < a:
        raise ValueError('Reversed access interval.')
    a, b = max(a, start), min(b, end)
    return (a, b) if a < b else None


def _merge(intervals):
    merged = []
    for a, b in sorted(intervals):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    return merged


def _selected_windows(timeline, predicate):
    return tuple(Window(a, b) for a, b in _merge(
        (s.start, s.end) for s in timeline if predicate(s.count)))


def summarize(windows_by_satellite, start, end):
    """Mapping: satellite ID -> windows. Merge each satellite before counting it.
    Raw positive clipped windows define pass statistics; overlapping duplicate
    windows of one satellite do not increase simultaneous satellite count.
    """
    start, end = validate_interval(start, end)
    events = {start: 0, end: 0}
    lengths = []
    for windows in windows_by_satellite.values():
        clipped = [x for w in windows if (x := _clip(w, start, end)) is not None]
        lengths.extend((b-a).total_seconds() for a,b in clipped)
        for a,b in _merge(clipped):
            events[a] = events.get(a, 0) + 1
            events[b] = events.get(b, 0) - 1
    timeline = []
    count = 0
    times = sorted(events)
    for a,b in zip(times, times[1:]):
        count += events[a]
        if timeline and timeline[-1].count == count:
            timeline[-1] = CountSegment(timeline[-1].start, b, count)
        else:
            timeline.append(CountSegment(a,b,count))
    return Coverage(tuple(timeline), _selected_windows(timeline, lambda n:n>0),
                    _selected_windows(timeline, lambda n:n==0), len(lengths),
                    fsum(lengths)/len(lengths) if lengths else 0.0)


def from_batch(result, start, end):
    if len({s.catalog_id for s in result.satellites}) != len(result.satellites):
        raise ValueError('Duplicate satellite ID.')
    report = summarize({s.catalog_id: [p.window for p in s.passes]
                        for s in result.satellites}, start, end)
    if abs(report.duration_s-result.duration_s)>1e-6 or abs(report.covered_s-result.covered_s)>1e-5:
        raise ValueError('Batch and coverage intervals are inconsistent.')
    return report


@dataclass(frozen=True)
class SiteResult:
    name: str
    station: Station
    coverage: Coverage
    age_warnings: int


def compare_sites(elements, sites, start, end, threshold=10., *, batch_runner=analyze_batch):
    """Equal scenario for named sites. Results preserve input ordering."""
    elements = tuple(elements)
    if not sites or len(sites)>100:
        raise ValueError('Use 1..100 sample sites.')
    results = []
    for name, station in sites.items():
        if not isinstance(name,str) or not name.strip() or not isinstance(station,Station):
            raise ValueError('Each site needs a name and Station.')
        batch = batch_runner(elements, station, start, end, threshold)
        results.append(SiteResult(name,station,from_batch(batch,start,end),
                                  sum(s.age_warning for s in batch.satellites)))
    return tuple(results)


@dataclass(frozen=True)
class GridPoint:
    station: Station
    weight: float  # proportional to spherical area of the full sampled cell
    bounds: tuple[float,float,float,float]  # south, west, north, east


def _inside(lat, lon, polygon):
    inside = False
    for (a,b),(c,d) in zip(polygon, polygon[1:]+polygon[:1]):
        cross = (lon-b)*(c-a)-(lat-a)*(d-b)
        if abs(cross)<1e-10 and min(a,c)<=lat<=max(a,c) and min(b,d)<=lon<=max(b,d):
            return True
        if (a>lat)!=(c>lat) and lon < b+(d-b)*(lat-a)/(c-a):
            inside = not inside
    return inside


def polygon_grid(vertices, rows=4, cols=4, height_m=0.):
    """Midpoint sampling on a simple polygon (lat, lon), no holes/dateline.
    Boundary cells are approximated as full cells; results are sample estimates.
    """
    polygon = tuple(tuple(p) for p in vertices)
    if len(polygon)>1 and polygon[0]==polygon[-1]:
        polygon = polygon[:-1]
    if len(polygon)<3 or len(set(polygon))!=len(polygon):
        raise ValueError('Expected at least three distinct polygon vertices.')
    if not isinstance(rows,int) or not isinstance(cols,int) or not (1<=rows and 1<=cols and rows*cols<=100):
        raise ValueError('Grid must have 1..100 cells.')
    for lat,lon in polygon:
        Station(lat,lon,height_m)
    south,north = min(p[0] for p in polygon),max(p[0] for p in polygon)
    west,east = min(p[1] for p in polygon),max(p[1] for p in polygon)
    if not south<north or not west<east or east-west>=180 or abs(south)==90 or abs(north)==90:
        raise ValueError('Degenerate, polar or dateline-spanning grid is unsupported.')
    # Reject crossings/touches between nonadjacent edges, including collinear overlaps.
    def orient(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def touches(a,b,c,d):
        if any(max(min(a[k],b[k]),min(c[k],d[k]))>min(max(a[k],b[k]),max(c[k],d[k])) for k in (0,1)):
            return False
        return orient(a,b,c)*orient(a,b,d)<=0 and orient(c,d,a)*orient(c,d,b)<=0
    edges = list(zip(polygon,polygon[1:]+polygon[:1]))
    for i,(a,b) in enumerate(edges):
        for j,(c,d) in enumerate(edges):
            if j>i+1 and not (i==0 and j==len(edges)-1) and touches(a,b,c,d):
                raise ValueError('Self-intersecting polygon.')
    if abs(fsum(a*d-b*c for (a,b),(c,d) in edges))<1e-12:
        raise ValueError('Zero-area polygon.')
    points=[]
    for i in range(rows):
        a,b = south+(north-south)*i/rows,south+(north-south)*(i+1)/rows
        for j in range(cols):
            c,d = west+(east-west)*j/cols,west+(east-west)*(j+1)/cols
            lat,lon=(a+b)/2,(c+d)/2
            if _inside(lat,lon,polygon):
                weight=(sin(radians(b))-sin(radians(a)))*radians(d-c)
                points.append(GridPoint(Station(lat,lon,height_m),weight,(a,c,b,d)))
    if not points:
        raise ValueError('No midpoint inside region; increase grid resolution.')
    return tuple(points)


@dataclass(frozen=True)
class RegionResult:
    points: tuple[GridPoint, ...]
    sites: tuple[SiteResult, ...]
    weighted_mean_percent: float
    all_samples_percent: float


def summarize_region(points, sites, start, end):
    points, sites = tuple(points),tuple(sites)
    if not points or len(points)!=len(sites):
        raise ValueError('Grid and site count must match.')
    if any(p.station!=s.station or not isfinite(p.weight) or p.weight<=0 for p,s in zip(points,sites)):
        raise ValueError('Invalid grid weights or unmatched stations.')
    start,end=validate_interval(start,end)
    if any(s.coverage.timeline[0].start!=start or s.coverage.timeline[-1].end!=end for s in sites):
        raise ValueError('Region sites must share the same scenario interval.')
    mean=fsum(p.weight*s.coverage.coverage_percent for p,s in zip(points,sites))/fsum(p.weight for p in points)
    simultaneous=summarize({i:s.coverage.windows for i,s in enumerate(sites)},start,end).at_least_percent(len(sites))
    return RegionResult(points,sites,mean,simultaneous)


def analyze_region(elements, points, start, end, threshold=10., *, batch_runner=analyze_batch):
    points=tuple(points)
    sites=compare_sites(elements,{f'P{i+1:03d}':p.station for i,p in enumerate(points)},
                        start,end,threshold,batch_runner=batch_runner)
    return summarize_region(points,sites,start,end)
