"""Reproducible offline historical example; not a current tracking service."""
from datetime import datetime, timezone
from core import TLE, Station, OrbitEngine

# Source: https://rhodesmill.org/skyfield/earth-satellites.html
ISS = TLE('ISS (ZARYA)',
          '1 25544U 98067A   14020.93268519  .00009878  00000-0  18200-3 0  5082',
          '2 25544  51.6498 109.4756 0003572  55.9686 274.8005 15.49815350868473')
STATION = Station(40.8939, -83.8917)
START = datetime(2014, 1, 23, tzinfo=timezone.utc)
END = datetime(2014, 1, 24, tzinfo=timezone.utc)


def main():
    engine = OrbitEngine(ISS, STATION)
    passes = engine.find_passes(START, END, 30)
    print('ASTRAVIS v0.1 | historical geometric access (UTC)')
    print('Satellite:', ISS.name, '| TLE epoch:', ISS.epoch.isoformat())
    for i, p in enumerate(passes, 1):
        w = p.window
        print(f'{i}: {w.start:%Y-%m-%d %H:%M:%S} -> {w.end:%H:%M:%S} | '
              f'{w.duration_s:.1f} s | peak {p.peak_elevation_deg:.2f} deg')
    print('Total passes:', len(passes))
    print('Geometry only; not a guarantee of communication.')


if __name__ == '__main__':
    main()
