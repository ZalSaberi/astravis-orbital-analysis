"""Persist a numeric Random Forest (JSON only; no pickle execution). Experimental fixed-domain estimator."""
import argparse, hashlib, json, math, os
from pathlib import Path
from time import perf_counter
from ml_engine import Case, FEATURES, SEED, read_dataset, simulate, DATA_KIND


def fit_model(dataset, dest):
    import numpy as np
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import GroupShuffleSplit
    samples,meta=read_dataset(dataset)
    if len(samples)!=300: raise ValueError('Prediction requires full 300-row dataset.')
    x=np.asarray([s.case.features() for s in samples]); y=np.asarray([s.coverage_percent for s in samples]); g=[s.case.group for s in samples]
    train,test=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED).split(x,y,g))
    rf=RandomForestRegressor(n_estimators=100,min_samples_leaf=2,random_state=SEED,n_jobs=1).fit(x[train],y[train])
    trees=[]
    for est in rf.estimators_:
        t=est.tree_; trees.append(dict(left=t.children_left.tolist(),right=t.children_right.tolist(),feature=t.feature.tolist(),threshold=t.threshold.tolist(),value=t.value[:,0,0].tolist()))
    data=dict(schema=1,kind=DATA_KIND,features=list(FEATURES),dataset_sha256=meta['sha256'],train_rows=len(train),test_rows=len(test),trees=trees)
    dest=Path(dest); dest.parent.mkdir(parents=True,exist_ok=True); tmp=dest.with_suffix('.tmp'); tmp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8'); os.replace(tmp,dest)
    return data


def infer(model,case):
    if model.get('schema')!=1 or model.get('kind')!=DATA_KIND or model.get('features')!=list(FEATURES) or len(model.get('trees',[]))!=100: raise ValueError('Invalid model schema.')
    # sklearn trees evaluate float32 features.
    import struct
    x=[struct.unpack('f',struct.pack('f',v))[0] for v in case.features()]; out=[]
    for t in model['trees']:
        n=len(t['left']); i=0
        if not 1<=n<=1000 or any(len(t[k])!=n for k in ('right','feature','threshold','value')): raise ValueError('Invalid tree arrays.')
        for _ in range(n):
            if not 0<=i<n: raise ValueError('Invalid tree index.')
            if t['left'][i]==-1 and t['right'][i]==-1:
                val=float(t['value'][i]);
                if not math.isfinite(val) or not 0<=val<=100: raise ValueError('Invalid leaf.')
                out.append(val); break
            j=t['feature'][i]; threshold=t['threshold'][i]
            if not 0<=j<len(x) or not math.isfinite(threshold): raise ValueError('Invalid tree feature.')
            i=t['left'][i] if x[j]<=threshold else t['right'][i]
        else: raise ValueError('Cyclic tree.')
    return sum(out)/len(out)


def predict(dataset,modelpath,case,physics=False):
    dataset=Path(dataset); modelpath=Path(modelpath)
    # Invalidate on dataset change; numerical artifact is rebuilt only when needed.
    digest=hashlib.sha256(dataset.read_bytes()).hexdigest()
    model=None
    if modelpath.exists() and modelpath.stat().st_size<20_000_000:
        try: model=json.loads(modelpath.read_text(encoding='utf8'))
        except (ValueError,OSError): pass
    if not model or model.get('dataset_sha256')!=digest:
        model=fit_model(dataset,modelpath)
    # Verify original dataset metadata too.
    _,meta=read_dataset(dataset)
    if meta['sha256']!=model['dataset_sha256']: raise ValueError('Dataset mismatch.')
    t=perf_counter(); value=infer(model,case); elapsed=perf_counter()-t
    actual=simulate(case).coverage_percent if physics else None
    return dict(estimated_percent=value,physics_percent=actual,delta_pp=None if actual is None else value-actual,inference_s=elapsed,features=dict(zip(FEATURES,case.features())),dataset_sha256=digest,experimental=True,assumptions=dict(start_utc=meta['start_utc'],end_utc=meta['end_utc'],longitude_deg=meta['longitude_deg'],height_m=meta['height_m'],planes=meta['planes']))


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--altitude',type=float,required=True); p.add_argument('--inclination',type=float,required=True); p.add_argument('--latitude',type=float,required=True); p.add_argument('--mask',type=float,required=True); p.add_argument('--count',type=int,required=True); p.add_argument('--phase',type=float,required=True); p.add_argument('--physics',action='store_true'); a=p.parse_args()
    out=Path('output/ml/full'); case=Case(0,a.altitude,a.inclination,a.latitude,a.mask,a.count,a.phase); result=predict(out/'dataset.csv',out/'forest.json',case,a.physics)
    from datetime import datetime, timezone
    result['estimated_at_utc']=datetime.now(timezone.utc).isoformat(); result['physics_comparison_requested']=a.physics
    directory=out/'estimates'; directory.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(result,indent=2,allow_nan=False); stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    (directory/f'estimate-{stamp}.json').write_text(payload,encoding='utf8'); tmp=out/'estimate.tmp'; tmp.write_text(payload,encoding='utf8'); os.replace(tmp,out/'estimate.json'); print(payload)
if __name__=='__main__': main()
