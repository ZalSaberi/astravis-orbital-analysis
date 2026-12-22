"""ASTRAVIS v0.1: historical, geometric satellite access prototype."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import isfinite
import warnings

UTC = timezone.utc


def as_utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError('An explicit timezone is required.')
    return value.astimezone(UTC)


def tle_checksum(line: str) -> int:
    return sum(int(c) if c in '0123456789' else int(c == '-')
               for c in line[:68]) % 10


@dataclass(frozen=True)
class TLE:
    name: str
    line1: str
    line2: str

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError('Satellite name is required.')
        for n, line in enumerate((self.line1, self.line2), 1):
            if (len(line) != 69 or not line.isascii()
                    or not line.startswith(f'{n} ') or line[-1] not in '0123456789'):
                raise ValueError(f'Invalid TLE line {n}: expected 69 ASCII characters.')
            if tle_checksum(line) != int(line[-1]):
                raise ValueError(f'Checksum failed on TLE line {n}.')
        if not self.line1[2:7].isdigit() or self.line1[2:7] != self.line2[2:7]:
            raise ValueError('Numeric catalog IDs must match (v0.1 supports numeric IDs).')
        # Validate epoch and basic orbit fields before passing to the library.
        _ = self.epoch
        try:
            inc = float(self.line2[8:16])
            ecc = float('0.' + self.line2[26:33])
            motion = float(self.line2[52:63])
        except ValueError as exc:
            raise ValueError('Invalid TLE orbital fields.') from exc
        if not (0 <= inc <= 180 and 0 <= ecc < 1 and isfinite(motion) and motion > 0):
            raise ValueError('TLE orbital fields out of range.')

    @property
    def epoch(self) -> datetime:
        import calendar
        try:
            year = int(self.line1[18:20])
            year += 1900 if year >= 57 else 2000
            day = float(self.line1[20:32])
            if not 1 <= day < (367 if calendar.isleap(year) else 366):
                raise ValueError('Invalid TLE epoch day.')
            return datetime(year, 1, 1, tzinfo=UTC) + timedelta(days=day - 1)
        except (ValueError, OverflowError) as exc:
            raise ValueError('Invalid TLE epoch.') from exc


@dataclass(frozen=True)
class Station:
    latitude_deg: float
    longitude_deg: float
    height_m: float = 0.0  # Above WGS84 ellipsoid

    def __post_init__(self):
        if not all(isfinite(x) for x in (self.latitude_deg, self.longitude_deg, self.height_m)):
            raise ValueError('Station coordinates must be finite.')
        if not (-90 <= self.latitude_deg <= 90 and -180 <= self.longitude_deg <= 180):
            raise ValueError('Station coordinates out of range.')


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime
    clipped_start: bool = False
    clipped_end: bool = False

    @property
    def duration_s(self) -> float:
        return (self.end - self.start).total_seconds()


def validate_interval(start, end):
    start, end = as_utc(start), as_utc(end)
    if end <= start:
        raise ValueError('End must be after start.')
    return start, end


# Skyfield 1.53 searches in floating-point TT Julian days. Converting a
# returned endpoint back to a Python UTC datetime can shift it by a few
# microseconds. Only normalize that narrow numerical fringe at the adapter;
# pair_events() remains strict for all callers.
EVENT_BOUNDARY_TOLERANCE = timedelta(milliseconds=1)


def normalize_search_events(start, end, events):
    """Clamp only tiny out-of-interval search results; reject larger errors."""
    start, end = validate_interval(start, end)
    normalized = []
    for t, code in events:
        t, code = as_utc(t), int(code)
        if code not in (0, 1, 2):
            raise ValueError('Unknown event code.')
        if t < start or t > end:
            boundary = start if t < start else end
            delta = abs(t - boundary)
            if delta > EVENT_BOUNDARY_TOLERANCE:
                raise ValueError(
                    f'Event outside analysis interval: code={code}, '
                    f'event={t.isoformat()}, start={start.isoformat()}, '
                    f'end={end.isoformat()}, offset_s={delta.total_seconds():.6f}')
            warnings.warn(
                f'Skyfield event boundary normalized: code={code}, '
                f'offset_s={delta.total_seconds():.6f}',
                RuntimeWarning, stacklevel=2)
            t = boundary
        normalized.append((t, code))
    return normalized


def pair_events(start, end, events, initially_visible):
    """Pair rise (0) and set (2); culmination (1) is not a boundary."""
    start, end = validate_interval(start, end)
    active = start if initially_visible else None
    clipped = bool(initially_visible)
    result = []
    for t, code in sorted((as_utc(t), int(c)) for t, c in events):
        if not start <= t <= end:
            raise ValueError('Event outside analysis interval.')
        if code == 0:
            if active is not None and t != start:
                raise ValueError('Unexpected repeated rise.')
            active, clipped = t, False
        elif code == 2:
            if active is None:
                if t == start:
                    continue
                raise ValueError('Set without active access.')
            if t > active:
                result.append(Window(active, t, clipped, False))
            active = None
        elif code != 1:
            raise ValueError('Unknown event code.')
    if active is not None and end > active:
        result.append(Window(active, end, clipped, True))
    return result


@dataclass(frozen=True)
class LookAngle:
    elevation_deg: float
    azimuth_deg: float
    range_km: float


@dataclass(frozen=True)
class Pass:
    window: Window
    peak_time: datetime
    peak_elevation_deg: float


class OrbitEngine:
    def __init__(self, tle: TLE, station: Station, *, timescale=None):
        from skyfield.api import EarthSatellite, load, wgs84
        self.tle = tle
        self.ts = timescale if timescale is not None else load.timescale(builtin=True)
        self.satellite = EarthSatellite(tle.line1, tle.line2, tle.name, self.ts)
        self._set_station(station)

    @classmethod
    def from_omm(cls, omm, station: Station, *, timescale=None):
        from skyfield.api import load
        obj = cls.__new__(cls)
        obj.tle = omm  # shared name/epoch interface
        obj.ts = timescale if timescale is not None else load.timescale(builtin=True)
        obj.satellite = omm.to_satellite(obj.ts)
        obj._set_station(station)
        return obj

    def _set_station(self, station):
        from skyfield.api import wgs84
        self.station = wgs84.latlon(station.latitude_deg, station.longitude_deg,
                                   elevation_m=station.height_m)
        self.relative = self.satellite - self.station

    def look(self, when: datetime) -> LookAngle:
        t = self.ts.from_datetime(as_utc(when))
        pos = self.relative.at(t)
        alt, az, distance = pos.altaz()  # No atmospheric refraction
        values = (float(alt.degrees), float(az.degrees), float(distance.km))
        if not all(isfinite(x) for x in values) or values[2] <= 0:
            raise RuntimeError('Invalid propagated geometry; inspect TLE and epoch.')
        return LookAngle(*values)

    def find_passes(self, start: datetime, end: datetime, min_elevation_deg=10.0):
        start, end = validate_interval(start, end)
        if not 0 <= min_elevation_deg < 90:
            raise ValueError('Elevation threshold must be in [0, 90).')
        if end - start > timedelta(days=7):
            raise ValueError('v0.1 supports at most seven days per analysis.')
        if max(abs(start - self.tle.epoch), abs(end - self.tle.epoch)) > timedelta(days=7):
            warnings.warn('Analysis is over seven days from the TLE epoch; '
                          'prediction may be unreliable.', RuntimeWarning, stacklevel=2)
        initially_visible = self.look(start).elevation_deg >= min_elevation_deg
        self.look(end)  # Fail explicitly if end geometry is invalid.
        t, codes = self.satellite.find_events(
            self.station, self.ts.from_datetime(start), self.ts.from_datetime(end),
            altitude_degrees=min_elevation_deg)
        events = normalize_search_events(
            start, end, ((ti.utc_datetime(), code) for ti, code in zip(t, codes)))
        windows = pair_events(start, end, events, initially_visible)
        result = []
        for window in windows:
            candidates = [window.start, window.end]
            candidates += [t for t, c in events if c == 1 and window.start <= t <= window.end]
            best = max(((self.look(t).elevation_deg, t) for t in candidates), key=lambda x: x[0])
            result.append(Pass(window, best[1], best[0]))
        return result
