"""Independent STK Desktop reference adapter (legacy AGI STK 12/13 Python API).
Requires licensed STK and its matching Python API. Does not use ASTRAVIS propagation.
Operator must review saved scenario/settings before sealing. No fallback on API failure.
"""
import argparse
import csv
import importlib
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from phase15 import verify
from validation import utc, iso, write_json, read_windows


def run(folder, api):
    m,els,p=verify(folder)
    desktop=importlib.import_module(f'agi.stk{api}.stkdesktop')
    obj=importlib.import_module(f'agi.stk{api}.stkobjects')
    app=desktop.STKDesktop.StartApplication(visible=True,userControl=True)
    root=app.Root
    root.UnitPreferences.Item('DateFormat').SetCurrentUnit('ISO-YMD')
    root.UnitPreferences.Item('DistanceUnit').SetCurrentUnit('km')
    root.UnitPreferences.Item('AngleUnit').SetCurrentUnit('deg')
    root.UnitPreferences.Item('TimeUnit').SetCurrentUnit('sec')
    def stk_time(s): return iso(utc(s)).removesuffix('Z')
    def utc_time(s): return iso(utc(str(s).removesuffix('Z')+'Z'))
    root.NewScenario('ASTRAVIS_Phase15')
    sc=root.CurrentScenario
    sc.SetTimePeriod(stk_time(m['start_utc']),stk_time(m['end_utc']))
    station=m['station']; sats={}; sites={}
    for mask in sorted({c['mask_deg'] for c in m['cases']}):
        fac=sc.Children.New(obj.AgESTKObjectType.eFacility,f'Geometric_M{int(mask)}')
        fac.UseTerrain=False
        fac.Position.AssignGeodetic(station['latitude_deg'],station['longitude_deg'],station['height_m']/1000.)
        con=fac.AccessConstraints.AddConstraint(obj.AgEAccessConstraints.eCstrElevationAngle)
        con.EnableMin=True; con.Min=mask; con.EnableMax=False
        sites[mask]=fac
    for e in els:
        cid=int(e.line1[2:7]); sat=sc.Children.New(obj.AgESTKObjectType.eSatellite,f'Sat_{cid:05d}')
        sat.SetPropagatorType(obj.AgEVePropagatorType.ePropagatorSGP4)
        prop=sat.Propagator
        prop.AutoUpdateEnabled=False
        prop.EphemerisInterval.SetImplicitInterval(sc.Vgt.EventIntervals.Item('AnalysisInterval'))
        prop.Step=5.0
        prop.CommonTasks.AddSegsFromFile(str(cid),str((folder/'reference_elements.tle').resolve()))
        prop.Propagate(); sats[cid]=sat
    windows=[]; peaks=[]
    for c in m['cases']:
        cid=c['case_id']; fac=sites[c['mask_deg']]; sat=sats[c['satellite_id']]
        access=fac.GetAccessToObject(sat)
        advanced=access.Advanced
        advanced.EnableLightTimeDelay=False
        # No light-time delay; use the documented no-aberration enum if available.
        advanced.AberrationType=obj.AgEAberrationType.eAberrationNone
        advanced.UsePreciseEventTimes=True
        advanced.UseFixedTimeStep=False
        advanced.MaxTimeStep=10.0; advanced.TimeConvergence=0.001
        access.ComputeAccess()
        intervals=access.ComputedAccessIntervalTimes
        if intervals.Count==0: windows.append((cid,'',''))
        for i in range(intervals.Count):
            a,b=intervals.GetInterval(i)
            aa,bb=utc_time(a),utc_time(b)
            windows.append((cid,aa,bb))
            # The STK AER data provider is independent of Skyfield. Sample at 1 s;
            # the reported peak is a sampled approximation, not an exact extremum.
            dp=access.DataProviders.Item('AER Data').Group.Item('Default')
            rr=dp.ExecElements(a,b,1.0,['Elevation'])
            values=rr.DataSets.GetDataSetByName('Elevation').GetValues()
            if not values: raise RuntimeError(f'No STK elevation samples for {cid}')
            peaks.append((cid,aa,bb,max(map(float,values))))
        print('STK completed',cid,flush=True)
    for name,rows,header in [('stk.csv',windows,['case_id','start_utc','end_utc']),('stk.peaks.csv',peaks,['case_id','start_utc','end_utc','peak_elevation_deg'])]:
        with (folder/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow(header); w.writerows(rows)
    read_windows(folder/'stk.csv',m)
    from scientific_acceptance import read_peaks
    read_peaks(folder/'stk.peaks.csv',read_windows(folder/'stk.csv',m),m)
    scenario_dir=folder/'stk_scenario'; scenario_dir.mkdir(exist_ok=True)
    root.SaveAs(str((scenario_dir/'ASTRAVIS_Phase15.sc').resolve()))
    write_json(folder/'stk_run_settings.json',{'api_major':api,'dataset':p['reference_tle_sha256'],'settings':'SGP4, frozen local TLE, WGS84 facility, terrain disabled, 10/30 deg, no light delay or aberration, 10s max event step, 0.001s time convergence, 1s sampled elevation peak','operator_review_required':True})
    print('STK_OUTPUT_READY; review terrain/refraction/EOP, version, settings and raw scenario before sealing.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--folder',type=Path,default=Path('output/phase15')); p.add_argument('--api',choices=['12','13'],default='12'); a=p.parse_args()
    run(a.folder,a.api)
