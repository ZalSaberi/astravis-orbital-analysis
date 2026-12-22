"""Offline historical ISS example, using the same fixed data as v0.1."""
from datetime import datetime, timedelta, timezone
from demo import ISS
from orbital_analysis import OrbitalAnalysis, write_ground_track


def main():
    a = OrbitalAnalysis(ISS)
    m = a.elements
    t = datetime(2014,1,23,11,18,7,tzinfo=timezone.utc)
    print('ASTRAVIS v0.3 | Historical Orbital Analysis (UTC)')
    print('Satellite:',ISS.name)
    print(f'Inclination: {m.inclination_deg:.4f} deg | RAAN: {m.raan_deg:.4f} deg')
    print(f'Eccentricity: {m.eccentricity:.7f} | Argument of perigee: {m.arg_perigee_deg:.4f} deg')
    print(f'Mean anomaly: {m.mean_anomaly_deg:.4f} deg | Mean motion: {m.mean_motion_rev_day:.8f} rev/day')
    print(f'Period: {m.period_s/60:.3f} min | Approx. semi-major axis: {m.semi_major_axis_km:.3f} km')
    print(f'Approx. perigee/apogee (equatorial radius proxy): {m.perigee_proxy_km:.3f} / {m.apogee_proxy_km:.3f} km')
    for frame in ('GCRS','ITRS','TEME'):
        s=a.state(t,frame)
        print(f'{frame} position (km): '+', '.join(f'{x:.3f}' for x in s.position_km))
        print(f'{frame} velocity (km/s): '+', '.join(f'{x:.6f}' for x in s.velocity_km_s))
        print(f'{frame} speed: {s.speed_km_s:.4f} km/s')
    track=a.ground_track(t,t+timedelta(hours=2),60)
    p=track[0]
    print(f'Latitude: {p.latitude_deg:.5f} deg | Longitude: {p.longitude_deg:.5f} deg | WGS84 height: {p.height_km:.3f} km')
    path=write_ground_track(track,'output/historical_ground_track.csv')
    print(f'Ground track: {len(track)} samples | {path.resolve()}')
    print('Mean elements are not instantaneous osculating elements.')

if __name__=='__main__': main()
