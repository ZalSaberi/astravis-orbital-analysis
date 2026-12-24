"""STK 11 COM adapter for ASTRAVIS Phase 15. Windows + licensed STK 11 required.
No orbital propagation is performed by ASTRAVIS in this adapter.
--probe calculates one case without writing reference CSVs.
"""
import argparse
import csv
import math
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def run(folder, probe=False):
    from phase15 import verify
    from validation import utc, iso, read_windows, write_json
    from scientific_acceptance import read_peaks
    from comtypes.client import CreateObject

    folder = folder.resolve()
    m, elements, provenance = verify(folder)
    cases = m['cases'][:1] if probe else m['cases']
    names = ('stk.csv', 'stk.peaks.csv', 'stk_run_settings.json')
    if not probe and any((folder / n).exists() for n in (*names, 'stk.csv.meta.json', 'stk.peaks.csv.meta.json')):
        raise RuntimeError('STK evidence already exists. Preserve it before starting a new run.')
    print(f'FROZEN_DATASET_OK | {len(elements)} satellites | {len(m["cases"])} cases', flush=True)
    app = CreateObject('STK11.Application')
    app.Visible = True
    app.UserControl = True
    root = app.Personality2
    from comtypes.gen import STKObjects as obj
    print('STK11_COM_OK', flush=True)
    if root.CurrentScenario:
        raise RuntimeError('An STK scenario is already open. Save and close it manually, then retry.')
    version_result = root.ExecuteCommand('GetStkVersion /')
    version = str(version_result.Item(0))
    print('STK_VERSION:', version, flush=True)
    for dimension, unit in [('DateFormat','ISO-YMD'), ('DistanceUnit','km'), ('AngleUnit','deg'), ('TimeUnit','sec')]:
        root.UnitPreferences.Item(dimension).SetCurrentUnit(unit)

    def stk_time(value):
        return iso(utc(value)).removesuffix('Z')

    def utc_time(value):
        return iso(utc(str(value).removesuffix('Z') + 'Z'))

    start, end = stk_time(m['start_utc']), stk_time(m['end_utc'])
    scenario_name = 'ASTRAVIS11_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    root.NewScenario(scenario_name)
    sc_obj = root.CurrentScenario
    sc = sc_obj.QueryInterface(obj.IAgScenario)
    sc.SetTimePeriod(start, end)
    station = m['station']
    sites, sats = {}, {}
    for mask in sorted({c['mask_deg'] for c in cases}):
        fac_obj = sc_obj.Children.New(obj.eFacility, f'Geometric_M{int(mask)}')
        fac = fac_obj.QueryInterface(obj.IAgFacility)
        fac.UseTerrain = False
        fac.HeightAboveGround = 0.0
        fac.Position.AssignGeodetic(station['latitude_deg'], station['longitude_deg'], station['height_m']/1000.0)
        con = fac_obj.AccessConstraints.AddConstraint(obj.eCstrElevationAngle).QueryInterface(obj.IAgAccessCnstrMinMax)
        con.EnableMin = True
        con.Min = mask
        con.EnableMax = False
        sites[mask] = fac_obj
        print('FACILITY_OK', mask, flush=True)
    needed = {c['satellite_id'] for c in cases}
    for e in elements:
        cid = int(e.line1[2:7])
        if cid not in needed:
            continue
        sat_obj = sc_obj.Children.New(obj.eSatellite, f'Sat_{cid:05d}')
        sat = sat_obj.QueryInterface(obj.IAgSatellite)
        sat.SetPropagatorType(obj.ePropagatorSGP4)
        prop = sat.Propagator.QueryInterface(obj.IAgVePropagatorSGP4)
        prop.AutoUpdateEnabled = False
        prop.EphemerisInterval.SetExplicitInterval(start, end)
        prop.Step = 5.0
        prop.CommonTasks.AddSegsFromFile(f'{cid:05d}', str(folder/'reference_elements.tle'))
        prop.Propagate()
        sats[cid] = sat_obj
        print('PROPAGATED', cid, flush=True)
    windows, peaks = [], []
    for i,c in enumerate(cases, 1):
        cid = c['case_id']
        access = sites[c['mask_deg']].GetAccessToObject(sats[c['satellite_id']])
        advanced = access.Advanced
        advanced.EnableLightTimeDelay = False
        # Aberration ignored when light-time delay is disabled.
        advanced.UsePreciseEventTimes = True
        advanced.UseFixedTimeStep = False
        advanced.MaxTimeStep = 10.0
        advanced.TimeConvergence = 0.001
        access.ComputeAccess()
        intervals = access.ComputedAccessIntervalTimes
        if intervals.Count == 0:
            windows.append((cid, '', ''))
        for k in range(intervals.Count):
            a,b = intervals.GetInterval(k)
            aa,bb = utc_time(a),utc_time(b)
            windows.append((cid,aa,bb))
            dp = access.DataProviders.GetDataPrvTimeVarFromPath('AER Data//Default')
            result = dp.ExecElements(a,b,1.0,('Elevation',))
            values = tuple(float(x) for x in result.DataSets.GetDataSetByName('Elevation').GetValues())
            if not values or not all(math.isfinite(x) for x in values):
                raise RuntimeError(f'Invalid STK elevation samples for {cid}')
            peaks.append((cid,aa,bb,max(values)))
        print(f'ACCESS {i}/{len(cases)} | {cid} | {intervals.Count} windows', flush=True)
    if probe:
        print('STK11_PROBE_OK | no evidence files written', flush=True)
        for row in windows: print(row)
        for row in peaks: print(row)
        return
    # Stage files separately, validate CSV schemas and completeness before publishing.
    with tempfile.TemporaryDirectory(prefix='stk11-',dir=folder) as tmp:
        stage = Path(tmp)
        for name, rows, header in [
            ('stk.csv', windows, ('case_id','start_utc','end_utc')),
            ('stk.peaks.csv', peaks, ('case_id','start_utc','end_utc','peak_elevation_deg')),
        ]:
            with (stage/name).open('w',newline='',encoding='utf-8') as f:
                w=csv.writer(f); w.writerow(header); w.writerows(rows)
        parsed = read_windows(stage/'stk.csv', m)
        read_peaks(stage/'stk.peaks.csv', parsed, m)
        verify(folder)
        scenario_dir = folder/'stk_scenario'/scenario_name
        scenario_dir.mkdir(parents=True,exist_ok=False)
        sc_path = scenario_dir/(scenario_name+'.sc')
        root.SaveAs(str(sc_path))
        write_json(stage/'stk_run_settings.json', {
            'api_major':11, 'api':'COM/comtypes', 'version_reported':version,
            'dataset':provenance['reference_tle_sha256'], 'case_count':len(cases),
            'settings':'SGP4; frozen local TLE; explicit scenario interval; geodetic facility; terrain disabled; height above ground zero; 10/30 deg; light delay off; aberration none; 10s max access step; 0.001s time convergence; peak sampled at 1s',
            'scenario':str(sc_path), 'operator_review_required':True,
            'review':'Confirm actual STK version, license, reference frame/EOP, refraction, constraints, and scenario before sealing.'})
        for name in names:
            if (folder/name).exists(): raise RuntimeError('Output already exists: '+name)
        for name in names: (stage/name).rename(folder/name)
    print('STK11_OUTPUT_READY | review scenario/settings before sealing', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=Path('output/phase15'))
    parser.add_argument('--probe',action='store_true')
    args=parser.parse_args()
    run(args.folder,args.probe)
