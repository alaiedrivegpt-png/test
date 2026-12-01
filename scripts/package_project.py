#!/usr/bin/env python3
import argparse,sys,zipfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from infrastructure.core import sha256
def files(root):
    for p in sorted(root.rglob('*')):
        if p.is_symlink(): raise ValueError('Symlink not permitted in release: '+str(p))
        if p.is_file() and not set(p.relative_to(root).parts)&{'.git','.venv','__pycache__'} and p.suffix!='.pyc': yield p
def static(root):
    return {p.relative_to(root).as_posix():sha256(p) for p in files(root) if p.name!='MANIFEST.sha256' and p.relative_to(root).parts[0] not in ('logs','results')}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['freeze-requirements','manifest','verify','archive']);ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--output',type=Path);a=ap.parse_args();root=a.root.resolve();baseline=root/'frozen_requirements.sha256';digest=sha256(root/'requirement.md')
    if a.action=='freeze-requirements':
        if baseline.exists(): raise ValueError('Baseline already frozen; use approved new version')
        baseline.write_text(digest+'  requirement.md\n');return
    if baseline.read_text().split()[0]!=digest: raise ValueError('Frozen requirements changed')
    manifest=root/'MANIFEST.sha256'
    if a.action=='manifest':
        if manifest.exists(): raise ValueError('Manifest already exists; preserve release and create new version')
        manifest.write_text(''.join(h+'  '+n+'\n' for n,h in static(root).items()));return
    expected=dict((n,h) for h,n in (l.split('  ',1) for l in manifest.read_text().splitlines()))
    if expected!=static(root): raise ValueError('Static manifest mismatch')
    if a.action=='archive':
        out=(a.output or root.parent/(root.name+'.zip')).resolve()
        if out.is_relative_to(root) or out.exists(): raise ValueError('Archive must be new and outside project')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for p in files(root):z.write(p,p.relative_to(root))
        with zipfile.ZipFile(out) as z:
            if z.testzip(): raise ValueError('ZIP CRC failed')
        print(json.dumps({'archive':str(out),'sha256':sha256(out)}))
    else: print('Manifest verified')
if __name__=='__main__':main()
