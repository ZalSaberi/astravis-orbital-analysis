"""Educational orbital analysis; units km, s, degrees, UTC.
Mean GP elements are not osculating elements. All vectors carry a frame label.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import pi, isfinite, hypot
import csv
from pathlib import Path
import warnings
from core import TLE, as_utc, validate_interval
from catalog import OMM

MU_EARTH = 398600.4418  # km^3/s^2; conventional two-body approximation
EARTH_RADIUS = 6378.137  # km; WGS84 equatorial radius, spherical altitude proxy


@dataclass(frozen=True)
class MeanElements:
    inclination_deg: float
    raan_deg: float
    eccentricity: float
    arg_perigee_deg: float
    mean_anomaly_deg: float
    mean_motion_rev_day: float

    def __post_init__(self):
        vals = (self.inclination_deg, self.raan_deg, self.eccentricity,
                self.arg_perigee_deg, self.mean_anomaly_deg, self.mean_motion_rev_day)
        if not all(isfinite(x) for x in vals):
            raise ValueError('Non-finite orbital elements')
        if not (0 <= self.inclination_deg <= 180 and 0 <= self.eccentricity < 1
                and self.mean_motion_rev_day > 0 and all(0 <= x < 360 for x in
                (self.raan_deg, self.arg_perigee_deg, self.mean_anomaly_deg))):
            raise ValueError('Mean elements out of range')

    @property
    def period_s(self):
        return 86400 / self.mean_motion_rev_day

    @property
    def semi_major_axis_km(self):
        return (MU_EARTH * (self.period_s / (2*pi))**2)**(1/3)

    @property
    def perigee_proxy_km(self):
        return self.semi_major_axis_km * (1-self.eccentricity) - EARTH_RADIUS

    @property
    def apogee_proxy_km(self):
        return self.semi_major_axis_km * (1+self.eccentricity) - EARTH_RADIUS


def mean_elements(element):
    """Extract GP mean elements without propagation or optional dependencies."""
    if isinstance(element, TLE):
        s = element.line2
        return MeanElements(float(s[8:16]), float(s[17:25]), float('0.'+s[26:33]),
                            float(s[34:42]), float(s[43:51]), float(s[52:63]))
    if isinstance(element, OMM):
        f = element.fields
        return MeanElements(*(float(f[k]) for k in ('INCLINATION','RA_OF_ASC_NODE',
            'ECCENTRICITY','ARG_OF_PERICENTER','MEAN_ANOMALY','MEAN_MOTION')))
    raise TypeError('Expected TLE or OMM')


@dataclass(frozen=True)
class State:
    time: datetime
    frame: str
    position_km: tuple
    velocity_km_s: tuple

    @property
    def radius_km(self): return hypot(*self.position_km)

    @property
    def speed_km_s(self): return hypot(*self.velocity_km_s)


@dataclass(frozen=True)
class GroundPoint:
    time: datetime
    latitude_deg: float
    longitude_deg: float
    height_km: float  # satellite height above WGS84 ellipsoid, NOT terrain


def sample_times(start, end, step_s=60):
    start, end = validate_interval(start, end)
    if not isinstance(step_s, int) or isinstance(step_s, bool) or step_s < 1:
        raise ValueError('Step must be a positive integer in seconds')
    if end-start > timedelta(days=7):
        raise ValueError('At most seven days per analysis')
    count = int((end-start).total_seconds() // step_s) + 1
    if count > 10001:
        raise ValueError('Too many samples; increase step')
    times = [start + timedelta(seconds=i*step_s) for i in range(count)]
    if times[-1] != end:
        if len(times) == 10001: raise ValueError('Too many samples; increase step')
        times.append(end)
    return times


def write_ground_track(points, path):
    """Export plain UTC CSV; no database or network dependency."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as stream:
        w = csv.writer(stream)
        w.writerow(['time_utc','latitude_deg','longitude_deg','height_wgs84_km'])
        for p in points:
            w.writerow([as_utc(p.time).isoformat(), f'{p.latitude_deg:.8f}',
                        f'{p.longitude_deg:.8f}', f'{p.height_km:.6f}'])
    return path


class OrbitalAnalysis:
    def __init__(self, element):
        from skyfield.api import EarthSatellite, load
        self.element = element
        self.elements = mean_elements(element)
        self.ts = load.timescale(builtin=True)
        self.satellite = (EarthSatellite(element.line1, element.line2, element.name, self.ts)
                          if isinstance(element, TLE) else element.to_satellite(self.ts))

    def _warn_age(self, *times):
        if any(abs(t-self.element.epoch) > timedelta(days=7) for t in times):
            warnings.warn('Analysis over seven days from element epoch; prediction may be unreliable.',
                          RuntimeWarning, stacklevel=3)

    def _position(self, t):
        import numpy as np
        p = self.satellite.at(t)
        if not (np.isfinite(p.xyz.km).all() and np.isfinite(p.velocity.km_per_s).all()):
            raise RuntimeError('Invalid propagated state')
        messages = p.message
        if isinstance(messages, (tuple,list,np.ndarray)):
            bad = any(bool(m) for m in messages)
        else:
            bad = bool(messages)
        if bad:
            raise RuntimeError(f'SGP4 propagation error: {messages}')
        return p

    def state(self, when, frame='GCRS'):
        from skyfield.framelib import itrs
        from skyfield.sgp4lib import TEME
        when = as_utc(when)
        if frame not in ('GCRS','ITRS','TEME'):
            raise ValueError('Frame must be GCRS, ITRS or TEME')
        self._warn_age(when)
        p = self._position(self.ts.from_datetime(when))
        r, v = (p.xyz, p.velocity) if frame == 'GCRS' else p.frame_xyz_and_velocity(
            itrs if frame == 'ITRS' else TEME)
        x, y = tuple(map(float,r.km)), tuple(map(float,v.km_per_s))
        if not all(isfinite(z) for z in (*x,*y)):
            raise RuntimeError('Invalid transformed state')
        return State(when, frame, x, y)

    def ground_track(self, start, end, step_s=60):
        from skyfield.api import wgs84
        import numpy as np
        times = sample_times(start,end,step_s)
        self._warn_age(times[0],times[-1])
        p = self._position(self.ts.from_datetimes(times))
        geo = wgs84.geographic_position_of(p)
        lat, lon, height = geo.latitude.degrees, geo.longitude.degrees, geo.elevation.km
        if not all(np.isfinite(a).all() for a in (lat,lon,height)):
            raise RuntimeError('Invalid geographic position')
        return [GroundPoint(t,float(a),float(b),float(c)) for t,a,b,c in zip(times,lat,lon,height)]
