"""Short-arc educational orbit dynamics. km, s, GCRS, UTC.
J2 uses a fixed symmetry axis aligned with GCRS z (approximation).
No drag, thrust, third bodies or higher harmonics.
"""
from dataclasses import dataclass
from datetime import timedelta
import csv
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from orbital_analysis import MU_EARTH, EARTH_RADIUS, State, sample_times
from core import as_utc

J2_EARTH = 1.08262668e-3
MODELS = ('two_body', 'j2')


def _vector(values):
    a = np.asarray(values, dtype=float)
    if a.shape != (3,) or not np.isfinite(a).all():
        raise ValueError('Expected finite 3-vector')
    return a


def acceleration(position_km, model='two_body'):
    """Gravitational acceleration (km/s²) in the fixed-axis model."""
    if model not in MODELS:
        raise ValueError('Unknown dynamics model')
    r = _vector(position_km)
    d = np.linalg.norm(r)
    if d == 0:
        raise ValueError('Zero radius')
    a = -MU_EARTH*r/d**3
    if model == 'j2':
        q = 5*(r[2]/d)**2
        a += 1.5*J2_EARTH*MU_EARTH*EARTH_RADIUS**2/d**5 * r * np.array([q-1, q-1, q-3])
    return a


def specific_energy(state, model='two_body'):
    """Kinetic plus model potential energy, km²/s²."""
    if model not in MODELS or state.frame != 'GCRS':
        raise ValueError('Unknown model or non-GCRS state')
    r, v = _vector(state.position_km), _vector(state.velocity_km_s)
    d = np.linalg.norm(r)
    if d == 0:
        raise ValueError('Zero radius')
    u = -MU_EARTH/d
    if model == 'j2':
        u += MU_EARTH/d*J2_EARTH*(EARTH_RADIUS/d)**2*(3*(r[2]/d)**2-1)/2
    return float(np.dot(v,v)/2 + u)


def angular_momentum(state):
    """Specific angular momentum vector, km²/s, non-rotating GCRS."""
    if state.frame != 'GCRS':
        raise ValueError('GCRS required')
    return np.cross(_vector(state.position_km), _vector(state.velocity_km_s))


def propagate(initial, end, model='two_body', step_s=60, *, rtol=1e-10, atol=1e-11):
    """Integrate from one GCRS Cartesian state, for at most 24 hours.
    step_s controls output sampling, not the adaptive integration step.
    A spherical Earth crossing terminates the run with an explicit error.
    """
    if initial.frame != 'GCRS' or model not in MODELS:
        raise ValueError('GCRS state and known model required')
    start, end = as_utc(initial.time), as_utc(end)
    if end-start > timedelta(hours=24):
        raise ValueError('Dynamics limited to 24 hours')
    times = sample_times(start, end, step_s)
    r, v = _vector(initial.position_km), _vector(initial.velocity_km_s)
    if np.linalg.norm(r) <= EARTH_RADIUS:
        raise ValueError('Initial state at or inside spherical Earth')
    if not (np.isfinite(rtol) and np.isfinite(atol) and 1e-13 <= rtol <= 1e-6 and 0 < atol <= 1e-6):
        raise ValueError('Invalid solver tolerance')
    seconds = np.array([(t-start).total_seconds() for t in times])
    def rhs(t, y):
        return np.concatenate((y[3:], acceleration(y[:3], model)))
    def surface(t, y):
        return np.linalg.norm(y[:3])-EARTH_RADIUS
    surface.terminal = True
    surface.direction = -1
    sol = solve_ivp(rhs, (0, seconds[-1]), np.r_[r,v], method='DOP853',
                    t_eval=seconds, rtol=rtol, atol=atol, max_step=120., events=surface)
    if sol.status == 1:
        raise RuntimeError('Trajectory intersects spherical Earth; model stopped')
    if not sol.success or len(sol.t) != len(times) or not np.isfinite(sol.y).all():
        raise RuntimeError(f'Integration failed: {sol.message}')
    return [State(t,'GCRS',tuple(map(float,y[:3])),tuple(map(float,y[3:])))
            for t,y in zip(times,sol.y.T)]


def ground_points(states, timescale):
    """Convert GCRS Cartesian states to WGS84 geographic points via Skyfield."""
    from skyfield.api import wgs84
    from skyfield.positionlib import Geocentric
    from skyfield.constants import AU_KM, DAY_S
    from orbital_analysis import GroundPoint
    result = []
    for s in states:
        if s.frame != 'GCRS':
            raise ValueError('GCRS required')
        p = Geocentric(_vector(s.position_km)/AU_KM,
                       _vector(s.velocity_km_s)*DAY_S/AU_KM,
                       t=timescale.from_datetime(as_utc(s.time)), center=399)
        g = wgs84.geographic_position_of(p)
        result.append(GroundPoint(s.time,float(g.latitude.degrees),float(g.longitude.degrees),float(g.elevation.km)))
    return result


def compare_states(reference, candidate):
    """Euclidean position and velocity differences at matched GCRS epochs."""
    if not reference or len(reference) != len(candidate):
        raise ValueError('Nonempty aligned series required')
    rows = []
    for a,b in zip(reference,candidate):
        if a.frame != 'GCRS' or b.frame != 'GCRS' or as_utc(a.time) != as_utc(b.time):
            raise ValueError('State frames or times differ')
        dr = np.linalg.norm(_vector(a.position_km)-_vector(b.position_km))
        dv = np.linalg.norm(_vector(a.velocity_km_s)-_vector(b.velocity_km_s))
        rows.append((as_utc(a.time),float(dr),float(dv)))
    return rows


def compare_models(analysis, start, end, step_s=60):
    """Common SGP4-derived Cartesian initial state, not GP mean elements."""
    if as_utc(end)-as_utc(start) > timedelta(hours=24):
        raise ValueError('Dynamics limited to 24 hours')
    times = sample_times(start,end,step_s)
    reference = [analysis.state(t,'GCRS') for t in times]
    return {'sgp4':reference, **{m:propagate(reference[0],end,m,step_s) for m in MODELS}}


def write_comparison(series, path):
    """Export both model differences against SGP4 (not truth errors)."""
    a = compare_states(series['sgp4'],series['two_body'])
    b = compare_states(series['sgp4'],series['j2'])
    path = Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['time_utc','two_body_position_diff_km','two_body_velocity_diff_km_s','j2_position_diff_km','j2_velocity_diff_km_s'])
        for (t,r,v),(_,rj,vj) in zip(a,b):
            w.writerow([t.isoformat(),f'{r:.9f}',f'{v:.9f}',f'{rj:.9f}',f'{vj:.9f}'])
    return path
