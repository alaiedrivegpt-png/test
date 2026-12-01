"""Apply the development sources to a clean new branch of the exact v1 baseline.
Never activates the candidate geometry or changes the original physical evidence.
"""
from pathlib import Path
import argparse, hashlib, shutil, subprocess
BASE=Path(__file__).resolve().parent
COMMIT='f0de2cf7310b5e7470b030cf3984fa37c398f59c'
CONFIG_HASH='661e7c8867ebeb7ec83fc6428820558042b8b492b1e8f701d6fec8c219b92828'
CI_HASH='d717a324208f5fbd497899c6ddc4632555f2e7799ff7775ddd8756c203769d46'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);a=p.parse_args();r=a.repo.resolve()
    def git(*args):return subprocess.check_output(['git','-C',str(r),*args],text=True).strip()
    if git('rev-parse','HEAD')!=COMMIT:raise SystemExit('Refusing: expected the exact v1 baseline commit')
    branch=git('branch','--show-current')
    if not branch or branch in ('main','v1'):raise SystemExit('Refusing: create a separate v2 development branch first')
    if git('status','--porcelain','--untracked-files=no'):raise SystemExit('Refusing: tracked working tree is not clean')
    if sha(r/'config/design.json')!=CONFIG_HASH or sha(r/'results/ci_summary.json')!=CI_HASH:raise SystemExit('Refusing: baseline content mismatch')
    files=['config/design_v1_reference.json','config/design_v2_candidate.json','scripts/corrective_actions.py','scripts/verify_corrective_kernel.py','scripts/run_analytical_regression.py','scripts/check_v1_regression.py','tests/test_corrective_actions.py','V2_DEVELOPMENT.md','results/v2_iteration_01.json','results/v2_iteration_02.json','results/v2_kernel_checks.json','results/v2_executed_summary.json','logs/v2_corrective_unit_tests.log','logs/v2_kernel_checks.log']
    source_map={k:k for k in files};source_map['logs/v2_corrective_unit_tests.log']='logs/corrective_unit_tests.log';source_map['logs/v2_kernel_checks.log']='logs/kernel_checks.log'
    for name,source in source_map.items():
        target=r/name
        if target.exists() and sha(target)!=sha(BASE/source):raise SystemExit('Refusing to overwrite: '+name)
    snap=r/'results/v1_ci_baseline.json'
    if snap.exists() and sha(snap)!=CI_HASH:raise SystemExit('Refusing to overwrite baseline summary')
    runner=r/'scripts/run_ci.py';s=runner.read_text()
    replacements={"'test_ci_runner','test_calculations','test_geometric_fit'":"'test_ci_runner','test_calculations','test_geometric_fit','test_corrective_actions'",'self.unit_count>=20':'self.unit_count>=46','All three mandatory test modules executed; at least 20 tests; exit 0':'All four mandatory test modules executed; at least 46 tests; exit 0',"'scripts/run_fem.py','scripts/render_fem.py']":"'scripts/run_fem.py','scripts/render_fem.py','scripts/corrective_actions.py','config/design_v1_reference.json','config/design_v2_candidate.json']"}
    for old,new in replacements.items():
        if s.count(old)!=1:raise SystemExit('Unexpected CI source; patch not applied: '+old)
        s=s.replace(old,new)
    for name,source in source_map.items():
        target=r/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BASE/source,target)
    shutil.copy2(r/'results/ci_summary.json',snap);runner.write_text(s)
    print('Applied development sources and added required new CI test module on branch',branch)
    print('Active design.json unchanged; rebuild and requalify candidate before release. See V2_DEVELOPMENT.md.')
if __name__=='__main__':main()
