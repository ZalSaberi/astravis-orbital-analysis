"""Batch access using the tested single-satellite engine; offline, geometric only."""
from dataclasses import dataclass
from datetime import timedelta
from math import isfinite
from core import TLE, Station, Pass, OrbitEngine, validate_interval
from catalog import serialize


@dataclass(frozen=True)
class SatelliteResult:
    catalog_id: int
    name: str
    passes: tuple[Pass, ...]
    age_warning: bool


@dataclass(frozen=True)
class BatchResult:
    satellites: tuple[SatelliteResult, ...]
    covered_s: float
    duration_s: float

    @property
    def pass_count(self):
        return sum(len(s.passes) for s in self.satellites)

    @property
    def coverage_percent(self):
        return 100 * self.covered_s / self.duration_s


def covered_seconds(windows, start, end):
    """Length of union, clipped to scenario; no double counting of overlaps."""
    start, end = validate_interval(start, end)
    intervals = sorted((max(start, w.start), min(end, w.end)) for w in windows)
    total = 0.0
    right = start
    for a, b in intervals:
        if b <= a or b <= right:
            continue
        total += (b - max(a, right)).total_seconds()
        right = b
    return total


def analyze_batch(elements, station, start, end, threshold=10.0, *, engine_factory=None):
    """One unique element set per satellite. A failed satellite fails the batch."""
    start, end = validate_interval(start, end)
    if end-start > timedelta(days=7):
        raise ValueError('Analysis limit: seven days.')
    if not isfinite(threshold) or not 0 <= threshold < 90:
        raise ValueError('Elevation threshold must be in [0, 90).')
    if not isinstance(station, Station):
        raise TypeError('Expected Station.')
    elements = list(elements)
    if not 1 <= len(elements) <= 100:
        raise ValueError('Batch must contain 1 to 100 satellites.')
    ids = [serialize(e)[0] for e in elements]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate satellite ID; select one element set per satellite.')
    if engine_factory is None:
        from skyfield.api import load
        ts = load.timescale(builtin=True)
        def engine_factory(element, station):
            if isinstance(element, TLE):
                return OrbitEngine(element, station, timescale=ts)
            return OrbitEngine.from_omm(element, station, timescale=ts)
    results = []
    for cid, element in zip(ids, elements):
        try:
            passes = tuple(engine_factory(element, station).find_passes(start, end, threshold))
        except Exception as exc:
            raise RuntimeError(f'Batch stopped at satellite {cid}: {exc}') from exc
        stale = max(abs(start-element.epoch), abs(end-element.epoch)) > timedelta(days=7)
        results.append(SatelliteResult(cid, element.name, passes, stale))
    total = covered_seconds((p.window for s in results for p in s.passes), start, end)
    return BatchResult(tuple(results), total, (end-start).total_seconds())


def synthetic_elements(count):
    """Deterministic, fictional historical LEO load fixture, NOT real catalog data."""
    if not 1 <= count <= 100:
        raise ValueError('Fixture count must be between 1 and 100.')
    from demo import ISS
    from core import tle_checksum
    result = []
    for i in range(count):
        cid = f'{90000+i:05d}'  # fixture-only identifiers
        line1 = ISS.line1[:2] + cid + ISS.line1[7:9] + '        ' + ISS.line1[17:68]
        # Distinct geometry, fixed historical epoch. Keep ISS-like eccentricity.
        inc = 35.0 + (i % 9)*5.0
        raan = (i*37.0) % 360
        anomaly = (i*71.0) % 360
        motion = 14.8 + (i%8)*0.1
        line2 = ('2 '+cid+' '+f'{inc:8.4f}'+' '+f'{raan:8.4f}'+' '+
                 ISS.line2[26:43]+f'{anomaly:8.4f}'+' '+f'{motion:11.8f}'+ISS.line2[63:68])
        assert len(line1)==len(line2)==68
        result.append(TLE(f'SYNTHETIC-{i+1:03d}', line1+str(tle_checksum(line1)),
                          line2+str(tle_checksum(line2))))
    return result
