"""Offline sensitivity of fictional circular LEO scenarios, for civil education.
Nominal altitudes specify approximate SGP4 mean motion, not actual height.
No optimization, live satellite selection, communications or maneuver planning.
"""
from dataclasses import dataclass, replace, fields
from datetime import timedelta
from math import isfinite, pi, sqrt
from core import Station, as_utc, validate_interval
from catalog import OMM
from batch import analyze_batch
from coverage_analysis import from_batch

MU = 398600.4418  # km^3/s^2
R = 6378.137  # km, equatorial proxy


@dataclass(frozen=True)
class Scenario:
    altitude_km: float = 600.0
    inclination_deg: float = 55.0
    count: int = 12
    planes: int = 3
    phase_fraction: float = 0.5  # adjacent-plane offset in units of in-plane slot
    mask_deg: float = 10.0

    def __post_init__(self):
        for name, low, high in [('altitude_km',400,1200), ('inclination_deg',0,180),
                                ('phase_fraction',0,1), ('mask_deg',0,80)]:
            value = getattr(self, name)
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(value) or not low <= value <= high:
                raise ValueError(f'{name} must be in [{low}, {high}].')
        if type(self.count) is not int or type(self.planes) is not int:
            raise ValueError('Count and planes must be integers.')
        if not 1 <= self.planes <= self.count <= 100 or self.count % self.planes:
            raise ValueError('Use 1..100 satellites equally divided among planes.')


def nominal_motion(altitude_km):
    """Approximate circular Kepler mean motion in rev/day."""
    if not isfinite(altitude_km) or not 400 <= altitude_km <= 1200:
        raise ValueError('Nominal altitude must be 400..1200 km.')
    return sqrt(MU/(R+altitude_km)**3)*86400/(2*pi)


def fictional_elements(scenario, epoch):
    """Build local fictional OMM records; IDs are placeholders, not real objects."""
    if not isinstance(scenario, Scenario):
        raise TypeError('Expected Scenario.')
    epoch = as_utc(epoch)
    slots = scenario.count // scenario.planes
    result = []
    for p in range(scenario.planes):
        for s in range(slots):
            i = p*slots+s
            result.append(OMM(dict(OBJECT_NAME=f'FICTIONAL-{i+1:03d}', OBJECT_ID='',
                EPOCH=epoch.isoformat(), NORAD_CAT_ID=90000+i, CLASSIFICATION_TYPE='U',
                MEAN_MOTION=nominal_motion(scenario.altitude_km), ECCENTRICITY=0.0,
                INCLINATION=scenario.inclination_deg, RA_OF_ASC_NODE=360*p/scenario.planes,
                ARG_OF_PERICENTER=0.0, MEAN_ANOMALY=(360*(s+p*scenario.phase_fraction)/slots)%360,
                EPHEMERIS_TYPE=0, ELEMENT_SET_NO=1, REV_AT_EPOCH=0, BSTAR=0,
                MEAN_MOTION_DOT=0, MEAN_MOTION_DDOT=0)))
    return tuple(result)


# Small fixed classroom experiment: one factor at a time, no search or ranking.
FACTORS = ('altitude_km','inclination_deg','count','phase_fraction','mask_deg')
DEFAULT_LEVELS = {'altitude_km':(450.,750.), 'inclination_deg':(40.,70.),
                  'count':(6,18), 'phase_fraction':(0.,1.), 'mask_deg':(5.,20.)}


def experiment_cases(base=Scenario(), levels=None):
    """Return baseline + one-factor-at-a-time cases, preserving declared order."""
    if not isinstance(base,Scenario):
        raise TypeError('Expected Scenario.')
    levels = DEFAULT_LEVELS if levels is None else levels
    if not levels or not set(levels) <= set(FACTORS):
        raise ValueError('Unsupported or empty factor set.')
    result = [('baseline', 'baseline', None, base)]
    for factor, values in levels.items():
        seen = {getattr(base,factor)}
        for value in values:
            scenario = replace(base, **{factor:value})
            if value in seen:
                continue
            seen.add(value)
            result.append((f'{factor}_{len(seen)-1}', factor, value, scenario))
            if len(result)>31:
                raise ValueError('Limit: 31 classroom scenarios.')
    return tuple(result)


@dataclass(frozen=True)
class Observation:
    case: str
    factor: str
    value: float | None
    scenario: Scenario
    coverage_percent: float
    max_gap_s: float
    mean_visible: float
    at_least_two_percent: float
    pass_count: int
    delta_coverage_pp: float
    delta_max_gap_s: float


def run_experiment(station, start, end, base=Scenario(), levels=None, *, batch_runner=analyze_batch):
    """Compare fictional cases on the same station and UTC interval, offline."""
    start,end=validate_interval(start,end)
    if not isinstance(station,Station) or end-start>timedelta(days=1):
        raise ValueError('Use one station and at most 24 hours.')
    results=[]
    for name,factor,value,scenario in experiment_cases(base,levels):
        elements=fictional_elements(scenario,start)
        batch=batch_runner(elements,station,start,end,scenario.mask_deg)
        c=from_batch(batch,start,end)
        if len(batch.satellites)!=scenario.count or any(s.age_warning for s in batch.satellites):
            raise ValueError('Unexpected incomplete or stale batch.')
        reference=results[0] if results else None
        results.append(Observation(name,factor,value,scenario,c.coverage_percent,c.max_gap_s,
                    c.mean_visible,c.at_least_percent(2),c.pass_count,
                    c.coverage_percent-reference.coverage_percent if reference else 0.,
                    c.max_gap_s-reference.max_gap_s if reference else 0.))
    return tuple(results)


def observation_row(obs):
    """Flatten parameters and measurements for CSV/JSON; no ranking."""
    return {f.name:getattr(obs,f.name) for f in fields(obs) if f.name!='scenario'} | {
        f.name:getattr(obs.scenario,f.name) for f in fields(obs.scenario)}
