"""Generalized CI primitives; derived from v1 ci_support.py."""
import hashlib,json,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
CODES={'PASS':0,'FAIL':1,'BLOCKED':2,'ERROR':3}
def now(): return datetime.now(timezone.utc).isoformat()
def sha256(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def path(root,name):
    root=Path(root).resolve(); p=(root/name).resolve()
    if not p.is_relative_to(root): raise ValueError('Path escapes project: '+str(name))
    return p
def hashes(root,names): return {n:sha256(path(root,n)) for n in names}
def audit_hashes(root,expected):
    if not isinstance(expected,dict) or not expected: raise ValueError('Missing provenance hashes')
    for n,h in expected.items():
        if sha256(path(root,n))!=h: raise ValueError('Changed evidence: '+n)
def check(id,requirements,status,message,next_action='',evidence=None,observed=None,criterion=None):
    if status not in CODES or not requirements or (status!='PASS' and not next_action): raise ValueError('Invalid check')
    return dict(id=id,requirements=requirements,status=status,message=message,next_action=next_action,evidence=evidence or [],observed=observed,criterion=criterion)
def verdict(checks):
    if not checks: return 'ERROR',3
    for s in ('ERROR','FAIL','BLOCKED','PASS'):
        if any(c['status']==s for c in checks): return s,CODES[s]
def run(command,root,log,timeout=1800):
    start=now(); t=time.monotonic()
    try:
        p=subprocess.run(command,cwd=root,capture_output=True,text=True,timeout=timeout)
        code,out,err=p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired as e: code,out,err=124,str(e.stdout or ''),str(e.stderr or '')+' timeout'
    except OSError as e: code,out,err=127,'',str(e)
    r=dict(command=command,started_at=start,finished_at=now(),duration_s=time.monotonic()-t,returncode=code,stdout=out,stderr=err)
    log.write(json.dumps(r)+'\n');log.flush()
    return r
def read_result(root,name,required,inputs,run_id):
    d=json.loads(path(root,name).read_text())
    if d.get('run_id')!=run_id or d.get('execution_complete') is not True: raise ValueError('Stale or incomplete execution')
    if not set(inputs)<=set(d.get('input_hashes',{})): raise ValueError('Missing mandatory input hashes')
    audit_hashes(root,d['input_hashes'])
    audit_hashes(root,d.get('artifact_hashes',{}))
    cs=d.get('checks')
    if not isinstance(cs,list) or not cs: raise ValueError('Empty checks')
    seen=set(); coverage=set()
    for c in cs:
        if not c.get('id') or c['id'] in seen or c.get('status') not in CODES or not c.get('requirements') or (c['status']!='PASS' and not c.get('next_action')): raise ValueError('Malformed check')
        if not set(c['requirements'])<=set(required): raise ValueError('Unexpected requirement')
        seen.add(c['id']);coverage.update(c['requirements'])
        for e in c.get('evidence',[]): 
            if e not in d['artifact_hashes']: raise ValueError('Unbound evidence')
    if coverage!=set(required): raise ValueError('Missing requirement coverage')
    return cs
def physical(root,record):
    if record is None: return 'BLOCKED','Missing authentic physical evidence'
    if not isinstance(record,dict) or record.get('status') not in ('PASS','FAIL','BLOCKED'): return 'ERROR','Malformed physical record'
    if record['status']!='PASS': return record['status'],record.get('note','Qualification not passed')
    if not all(record.get(k) for k in ('operator','date','observations','evidence_hashes')): return 'BLOCKED','Incomplete physical evidence'
    try: audit_hashes(root,record['evidence_hashes'])
    except (ValueError,OSError) as e: return 'ERROR',str(e)
    return 'PASS','Evidence present; authenticity requires human review'
