"""Isolate each scientific GUI run. Never infer scenario identity from a filename."""
from pathlib import Path
from datetime import datetime,timezone
import json, hashlib, uuid, os
ISOLATED={'passes','coverage','orbit','dynamics','sensitivity','emergency'}
def signature(key,values,root=None):
    v=dict(values)
    if v.get('file'):
        path=Path(v['file']).resolve(); v['file']=str(path); v['file_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    if key=='orbit' and v.get('id') and root is not None:
        from catalog import Catalog
        records=Catalog(root/'data/catalog.sqlite3').records(int(v['id'])); index=int(v.get('record',0))
        if not 0<=index<len(records): raise ValueError('Catalog record not found.')
        r=records[index]; v['record_digest']=hashlib.sha256((r.format+'\0'+r.payload+'\0'+r.source).encode()).hexdigest()
    return hashlib.sha256(json.dumps([key,v],sort_keys=True,allow_nan=False).encode()).hexdigest()
def create(root,key,values):
    digest=signature(key,values,root); run=root/'output'/'runs'/f'{key}-{uuid.uuid4().hex[:12]}'; run.mkdir(parents=True); return run,digest
def finish(run,key,values,digest,expected):
    if not expected or any(not (run/'output'/p).is_file() for p in expected): raise ValueError('Incomplete outputs; run is not published.')
    data={'key':key,'signature':digest,'values':values,'completed_utc':datetime.now(timezone.utc).isoformat(),'files':{p:hashlib.sha256((run/'output'/p).read_bytes()).hexdigest() for p in expected}}
    tmp=run/'manifest.tmp'; tmp.write_text(json.dumps(data,indent=2),encoding='utf8'); os.replace(tmp,run/'manifest.json')
def latest(root,key,values):
    try: digest=signature(key,values,root)
    except (OSError,ValueError): return None
    candidates=[]
    for manifest in (root/'output'/'runs').glob(key+'-*/manifest.json'):
        try:
            m=json.loads(manifest.read_text(encoding='utf8'))
            if m['key']!=key or m['signature']!=digest: continue
            folder=manifest.parent
            if not m['files'] or any(not (folder/'output'/p).resolve().is_relative_to((folder/'output').resolve()) or hashlib.sha256((folder/'output'/p).read_bytes()).hexdigest()!=h for p,h in m['files'].items()): continue
            candidates.append((m['completed_utc'],folder))
        except (OSError,KeyError,ValueError,TypeError): continue
    return max(candidates)[1] if candidates else None
