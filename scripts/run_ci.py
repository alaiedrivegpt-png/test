#!/usr/bin/env python3
import argparse,json,sys,uuid,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from infrastructure.core import *
from infrastructure.reporting import save
def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--mode',choices=['selftest','audit','full'],default='audit');a=p.parse_args()
    root=a.root.resolve();run_id=uuid.uuid4().hex; (root/'logs').mkdir(exist_ok=True)
    logfile=root/'logs'/('ci_'+run_id+'.log');cs=[];stages=[];reqs={};functional=False;versions={'python':platform.python_version()};source={}
    with logfile.open('w') as log:
        r=run([sys.executable,'-m','unittest','discover','-s','tests','-v'],root,log);stages.append(r)
        import re
        m=re.search(r'Ran (\d+) tests?',r['stderr']+'\n'+r['stdout'])
        functional=r['returncode']==0 and bool(m and int(m.group(1))>0)
        if not functional: cs.append(check('selftest',['INFRA'],'ERROR','Test system failed','Repair tests and rerun'))
        elif a.mode=='selftest': cs.append(check('selftest',['INFRA'],'PASS','Tests passed'))
        if a.mode!='selftest' and functional:
            try:
                cfg=json.loads((root/'config/project.json').read_text());policy=json.loads((root/'config/tools.json').read_text())
                reqs={r['id'] for r in cfg['requirements']}
                if not reqs or len(reqs)!=len(cfg['requirements']): raise ValueError('Empty or duplicate requirements')
                reqs={k:[] for k in sorted(reqs)}
                inputs=cfg['inputs'];source=hashes(root,inputs)
                if not {'requirement.md','config/project.json','config/tools.json'}<=set(inputs): raise ValueError('Missing required baseline inputs')
                if (root/'frozen_requirements.sha256').read_text().split()[0]!=source['requirement.md']: raise ValueError('Requirements not frozen or changed')
                for s in cfg['stages']:
                    ids=s['requirements']
                    if not ids or not set(ids)<=set(reqs): raise ValueError('Invalid stage mapping')
                    try:
                        cmd=s[a.mode];exe=cmd[0]
                        if exe not in policy['approved_executables']: raise ValueError('Unapproved executable: '+exe)
                        version_command=s['version_command']
                        if version_command[0]!=exe: raise ValueError('Version command must use approved executable')
                        if exe=='python': cmd=[sys.executable]+cmd[1:];version_command=[sys.executable]+version_command[1:]
                        v=run(version_command,root,log);stages.append(v)
                        if v['returncode']: raise ValueError('Version probe failed')
                        versions[exe]=(v['stdout']+v['stderr']).strip()
                        cmd=cmd+[ '--run-id',run_id ]
                        r=run(cmd,root,log);stages.append(r)
                        if r['returncode'] not in (0,1,2): raise ValueError('Stage execution error')
                        sc=read_result(root,s['result'],ids,inputs,run_id)
                        if verdict(sc)[1]!=r['returncode']: raise ValueError('Exit/result mismatch')
                        cs.extend(sc)
                    except Exception as e: cs.append(check(s['id'],ids,'ERROR',str(e),'Repair stage or evidence and rerun'))
                for item in cfg['physical']:
                    if not item['requirements'] or not set(item['requirements'])<=set(reqs): raise ValueError('Invalid physical mapping')
                    status,msg=physical(root,item['record']);cs.append(check(item['id'],item['requirements'],status,msg,'' if status=='PASS' else 'Complete authentic qualification'))
                for item in cfg['required_artifacts']:
                    if not item['requirements'] or not set(item['requirements'])<=set(reqs): raise ValueError('Invalid artifact mapping')
                    ok=path(root,item['path']).is_file()
                    cs.append(check('artifact:'+item['path'],item['requirements'],'PASS' if ok else 'BLOCKED','Artifact presence check','' if ok else 'Produce required artifact'))
                for k in reqs:
                    if not any(k in c['requirements'] for c in cs): cs.append(check('coverage:'+k,[k],'BLOCKED','No verification configured','Implement independent checks'))
                if hashes(root,inputs)!=source: raise ValueError('Inputs changed during run')
                if len({c['id'] for c in cs})!=len(cs): raise ValueError('Duplicate check IDs across stages')
            except Exception as e: cs.append(check('configuration',['INFRA'],'ERROR',str(e),'Repair configuration and rerun'))
        status,code=verdict(cs)
        matrix={k:verdict([c for c in cs if k in c['requirements']])[0] for k in reqs}
        log.write(json.dumps({'status':status,'exit_code':code})+'\n')
    summary=dict(run_id=run_id,mode=a.mode,test_system_functional=functional,engineering_release='NOT_EVALUATED' if a.mode=='selftest' else status,project_complete=a.mode!='selftest' and status=='PASS',checks=cs,requirements=matrix,stages=stages,tool_versions=versions,input_hashes=source,log_file=str(logfile.relative_to(root)),log_sha256=sha256(logfile),exit_code=code)
    save(root,summary);print(json.dumps({k:summary[k] for k in ('run_id','mode','test_system_functional','engineering_release','exit_code')},indent=2));return code
if __name__=='__main__':raise SystemExit(main())
