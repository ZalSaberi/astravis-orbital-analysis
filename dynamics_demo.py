"""Offline historical ISS model comparison; not independent validation."""
import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np
from demo import ISS
from orbital_analysis import OrbitalAnalysis, write_ground_track
from dynamics import compare_models, compare_states, ground_points, specific_energy, angular_momentum, write_comparison


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--hours',type=int,default=6,choices=range(1,25),metavar='1..24')
    p.add_argument('--step',type=int,default=60)
    args=p.parse_args()
    start=datetime(2014,1,23,11,18,7,tzinfo=timezone.utc)
    end=start+timedelta(hours=args.hours)
    analysis=OrbitalAnalysis(ISS)
    series=compare_models(analysis,start,end,args.step)
    print('ASTRAVIS v0.6 | Historical orbit dynamics comparison (UTC)')
    print(f'Satellite: {ISS.name} | GCRS | {args.hours} h | {len(series["sgp4"])} samples')
    print('Integrator: DOP853 | rtol=1e-10 | atol=1e-11')
    print('J2 symmetry axis: fixed GCRS z (approximation)')
    summary={}
    for model in ('two_body','j2'):
        states=series[model]
        d=compare_states(series['sgp4'],states)
        e0=specific_energy(states[0],model)
        h0=angular_momentum(states[0])
        ed=max(abs(specific_energy(s,model)-e0) for s in states)/abs(e0)
        hd=max(np.linalg.norm(angular_momentum(s)-h0) if model=='two_body' else abs(angular_momentum(s)[2]-h0[2]) for s in states)/np.linalg.norm(h0)
        summary[model]=dict(final_position_diff_km=float(d[-1][1]),max_position_diff_km=float(max(x[1] for x in d)),final_velocity_diff_km_s=float(d[-1][2]),relative_energy_drift=float(ed),normalized_momentum_drift=float(hd),momentum_component='vector' if model=='two_body' else 'z')
        print(f'{model}: final position diff {d[-1][1]:.6f} km | max {max(x[1] for x in d):.6f} km | final velocity diff {d[-1][2]:.6f} km/s')
        print(f'  max relative energy drift {ed:.3e} | normalized {"h vector" if model=="two_body" else "h_z"} drift {hd:.3e}')
    for name,states in series.items():
        points=ground_points(states,analysis.ts)
        write_ground_track(points,Path('output')/f'{name}_track.csv')
    print('Comparison:',write_comparison(series,'output/dynamics_comparison.csv'))
    import json
    Path('output/dynamics_summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf8')
    print('Model differences, not truth errors. No drag, maneuvers or communication guarantees.')

if __name__=='__main__': main()
