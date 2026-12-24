"""Qt-free command definitions and bounded, local report previews."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Each field: key, label, default, min, max or allowed options. No shell execution.
PAGES = {
    'catalog': ('Satellite catalog', 'Import local TLE / OMM or explicitly sync public GP data in Online Data Center.',
        [('search','Search name or ID','',None,None), ('file','Local elements file','', 'file',None)], [('Inspect / import','catalog')]),
    'orbit': ('Orbital mechanics', 'Select a catalog record or use the historical ISS fixture.', [('id','Catalog ID (0 = ISS fixture)',0,0,999999999),('record','Record index (0 = latest)',0,0,10000),('start','Start UTC (optional)','','text',None)], [('Analyze orbit','orbit')]),
    'passes': ('Pass explorer', 'Historical or local-file single-site geometric access. Synthetic fixtures are not real satellites.',
        [('count','Satellites',50,1,100),('days','Duration (days)',1,1,7),('runs','Benchmark runs',1,1,10),('lat','Latitude (deg)',40.8939,-90.0,90.0),('lon','Longitude (deg)',-83.8917,-180.0,180.0),('height','Height (m)',0.0,-500.0,10000.0),('mask','Elevation mask (deg)',10.0,0.0,89.9),('file','Local TLE / OMM (optional)','','file',None),('start','Start UTC (required for local file)','','text',None)], [('Run access analysis','passes')]),
    'coverage': ('Regional coverage', 'Synthetic or local-element geometric coverage of a rectangular region.',
        [('count','Satellites',10,1,100),('rows','Grid rows',4,1,10),('cols','Grid columns',4,1,10),('south','South latitude',39.8939,-88.0,88.0),('north','North latitude',41.8939,-88.0,88.0),('west','West longitude',-84.8917,-180.0,180.0),('east','East longitude',-82.8917,-180.0,180.0),('days','Duration (days)',1,1,7),('mask','Elevation mask (deg)',10.,0.,89.9),('file','Local elements file','','file',None),('start','Start UTC','','text',None)], [('Analyze coverage','coverage')]),
    'emergency': ('Emergency communication planner', 'Hypothetical civilian disaster research · geometry only · no service or rescue guarantee.',
        [('mode','Data mode','synthetic',('synthetic','local_file'),None),('count','Satellites',12,1,100),('lat','Center latitude',36.3,-86.,86.),('lon','Center longitude',59.6,-177.,177.),('span','Half span (deg)',.25,.01,2.),('grid','Grid side',3,1,5),('days','Duration (days)',1,1,7),('mask','Elevation mask (deg)',10.,0.,89.9),('height','Height (m)',0.,-500.,10000.),('file','Elements file','','file',None),('start','Start UTC','','text',None)], [('Analyze research case','emergency')]),
    'dynamics': ('Orbit dynamics', 'Compare two-body, J2 and SGP4 from a common historical ISS state.',
        [('hours','Duration (hours)',6,1,24),('step','Sample interval (seconds)',60,10,600)], [('Compare models','dynamics')]),
    'sensitivity': ('Sensitivity lab', 'One-factor-at-a-time fictional constellation experiments.',
        [('hours','Duration (hours)','24',('6','12','24'),None),('factor','Factor','all',('all','altitude_km','inclination_deg','count','phase_fraction','mask_deg'),None)], [('Run experiment','sensitivity')]),
    'ml': ('Machine learning lab', 'Experimental surrogate for simulated coverage only. No operational forecast.',
        [('mode','Dataset','full',('smoke','full'),None)], [('Generate & train','ml'),('Reuse verified dataset','ml_reuse')]),
    'validation': ('Scientific validation', 'Phase 15 submitted real-data evidence · legacy experiments separate · not formal acceptance.',
        [], [('Audit Phase 15 evidence','phase15_audit'),('Legacy self-check','self_check'),('Legacy synthetic cases','prepare'),('Legacy compute','compute')]),
    'tests': ('Diagnostics', 'Run the full regression suite using this same Python interpreter.', [], [('Run all tests','tests')]),
}

def arguments(action, values=None):
    v = values or {}
    def flags(pairs):
        return [s for flag, val in pairs for s in (flag,str(val))]
    if action=='catalog':
        args=['catalog_demo.py','--catalog-only','--search',v.get('search','')]
        if v.get('file'): args+=['--import-file',v['file']]
        return args
    if action=='orbit':
        a=['orbit_demo.py']
        if v.get('id'): a+=flags([('--db',ROOT/'data/catalog.sqlite3'),('--id',v['id']),('--record',v.get('record',0))])
        if v.get('start'): a+=flags([('--start',v['start'])])
        return a
    if action=='passes':
        args=['batch_demo.py']+flags([('--count',v['count']),('--days',v['days']),('--runs',v['runs']),('--lat',v['lat']),('--lon',v['lon']),('--height-m',v['height']),('--threshold',v['mask'])])
        if v.get('file') and not v.get('start'): raise ValueError('Local elements require explicit ISO start with timezone.')
        if v.get('file'): args+=['--file',v['file']]
        if v.get('start'): args+=['--start',v['start']]
        return args+['--skyplot']
    if action=='coverage':
        a=['coverage_demo.py']+flags([('--count',v['count']),('--rows',v['rows']),('--cols',v['cols'])])+flags([('--'+k,v[k]) for k in ('south','north','west','east','days') if k in v])+flags([('--threshold',v.get('mask',10))])
        if bool(v.get('file'))!=bool(v.get('start')): raise ValueError('Local coverage requires both elements file and explicit UTC start.')
        if v.get('file'): a+=['--file',v['file'],'--start',v['start']]
        return a
    if action=='emergency':
        if v['mode']=='local_file' and not (v.get('file') and v.get('start')): raise ValueError('Local mode needs file and UTC start.')
        if v['mode']=='synthetic' and (v.get('file') or v.get('start')): raise ValueError('Clear local file/start in synthetic mode.')
        a=['emergency_demo.py','--output','output']+flags([('--'+k,v[k]) for k in ('mode','count','lat','lon','span','grid','days','mask','height')])
        if v.get('file'): a+=['--file',v['file'],'--start',v['start']]
        return a
    if action=='dynamics': return ['dynamics_demo.py']+flags([('--hours',v['hours']),('--step',v['step'])])
    if action=='sensitivity': return ['sensitivity_demo.py']+flags([('--hours',v['hours']),('--factor',v['factor'])])
    if action in ('ml','ml_reuse'): return ['ml_demo.py','--mode',v['mode']]+(['--reuse'] if action=='ml_reuse' else [])
    if action in ('self_check','prepare','compute'): return ['validation_demo.py',action.replace('_','-')]
    if action=='acceptance_audit': return ['scientific_acceptance.py']
    if action=='phase15_audit': return ['phase15.py','audit']
    if action=='tests': return ['-m','unittest','discover','-s','tests','-v']
    raise ValueError('Unknown workspace action')

def outputs(action, v):
    if action=='passes':
        s=f"batch_{v['count']}_{v['days']}d"; return [s+'.json',s+'_passes.csv',s+'_skyplot.csv']
    if action=='orbit': return ['historical_ground_track.csv','orbit_summary.json','orbit_speed.csv']
    if action=='coverage': return ['coverage_report.json','coverage_sites.csv','coverage_region.csv','coverage_timeline.csv','coverage_gaps.csv','coverage_heatmap.svg']
    if action=='emergency':
        from emergency_demo import FILES
        return list(FILES)
    if action=='dynamics': return ['dynamics_comparison.csv','two_body_track.csv','j2_track.csv','sgp4_track.csv','dynamics_summary.json']
    if action=='sensitivity':
        s=f"sensitivity_{v['factor']}_{v['hours']}h"; return [s+'.json',s+'.csv']
    if action in ('ml','ml_reuse'): return [f"ml/{v['mode']}/{s}" for s in ('metrics.json','predictions.csv','dataset.csv')]
    if action=='self_check': return ['validation/self_check_report.json','validation/self_check_details.csv']
    if action=='prepare': return ['validation/manifest.json','validation/reference_template.csv']
    if action=='compute': return ['validation/astravis.csv','validation/astravis.meta.json','validation/astravis.peaks.csv','validation/astravis.peaks.csv.meta.json']
    if action=='acceptance_audit': return ['validation/acceptance_report.json','validation/acceptance_summary.csv']
    if action=='phase15_audit': return ['phase15/phase15_acceptance.json','phase15/phase15_summary.csv']
    return []

def report_files(root=ROOT):
    base=root/'output'
    result=[]
    for p in base.rglob('*'):
        if not p.is_file() or p.suffix.lower() not in ('.csv','.json','.svg') or not p.resolve().is_relative_to(base.resolve()): continue
        rel=p.relative_to(base)
        if rel.parts[0]=='runs' and len(rel.parts)>2 and not (base/'runs'/rel.parts[1]/'manifest.json').is_file(): continue
        if p.name=='forest.json': continue
        result.append(rel.as_posix())
    return sorted(result)

def report_path(name, root=ROOT):
    base=(root/'output').resolve(); path=(base/name).resolve()
    if not path.is_relative_to(base) or path.suffix.lower() not in ('.csv','.json','.svg'):
        raise ValueError('Invalid report path')
    return path

def preview(name, root=ROOT, limit=200):
    path=report_path(name,root)
    if path.suffix.lower()=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:
            r=csv.reader(f); head=next(r,[])
            from itertools import islice
            return 'table',(head,list(islice(r,limit)))
    if path.suffix.lower()=='.json':
        if path.stat().st_size>2_000_000: raise ValueError('JSON too large for inline preview; open externally.')
        return 'json',json.loads(path.read_text(encoding='utf-8-sig'))
    return 'svg',path

def model_metrics(root=ROOT):
    try:
        _, report=preview('ml/full/metrics.json',root)
        dataset=root/'output/ml/full/dataset.csv'
        if dataset.exists() and report.get('dataset_sha256'):
            import hashlib
            if hashlib.sha256(dataset.read_bytes()).hexdigest()!=report['dataset_sha256']: return []
        models=report['models']; result=[]
        for name in ('mean','linear','random_forest'):
            m=models[name]; result.append((name,float(m['mae_pp']),float(m['rmse_pp']),m['r2']))
        return result
    except (OSError,ValueError,TypeError,KeyError): return []
