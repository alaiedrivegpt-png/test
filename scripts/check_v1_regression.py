"""Strict gate for a fresh full v2 CI run versus the 208 original PASS check IDs."""
from pathlib import Path
import argparse, hashlib, json, re
ROOT=Path(__file__).resolve().parents[1]
BASELINE_HASH='d717a324208f5fbd497899c6ddc4632555f2e7799ff7775ddd8756c203769d46'
NEW_TESTS=['test_CA01_core_tolerance_and_fixed_rib_geometry','test_CA03_continuous_coupon_coverage','test_CA04_sleeve_projection_and_fixture_stack','test_bom_checks_each_purchased_row','test_fit_requires_current_design_and_matching_coupon','test_full_fit_requires_actual_corners','test_manifest_consistency_and_explicit_notebook_exclusion','test_missing_and_bad_openings','test_press_fit_can_close_only_with_qualified_records','test_proof_needs_cases_and_actual_measurements']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def within(root,name):
    p=(root/name).resolve();p.relative_to(root.resolve());return p

def check(root,baseline,current):
    baseline=Path(baseline);current=Path(current);root=Path(root).resolve()
    old=json.loads(baseline.read_text());new=json.loads(current.read_text());issues=[]
    if sha(baseline)!=BASELINE_HASH:issues.append('Baseline summary SHA-256 differs from frozen v1 report')
    passed={c['id'] for c in old['checks'] if c['status']=='PASS'}
    if len(passed)!=208:issues.append('Expected exactly 208 baseline PASS IDs')
    statuses={c['id']:c['status'] for c in new['checks']}
    if len(statuses)!=len(new['checks']):issues.append('Duplicate current check IDs')
    missing=sorted(passed-statuses.keys());regressed=sorted(k for k in passed&statuses.keys() if statuses[k]!='PASS')
    if missing or regressed:issues.append('A previously passing check is missing or regressed')
    if new.get('mode')!='full' or new.get('run_id')==old.get('run_id') or new.get('completed_at','')<=old.get('completed_at',''):issues.append('A fresh full CI run is required')
    if new.get('unit_tests_run',0)<53 or new.get('test_system_functional') is not True:issues.append('At least 53 successfully executed unit tests required')
    if any(s in ('FAIL','ERROR') for s in statuses.values()):issues.append('Current run contains FAIL or ERROR checks')
    try:
        log=within(root,new['log_file'])
        if sha(log)!=new.get('log_sha256'):issues.append('Current log hash mismatch')
        txt=log.read_text(errors='replace')
        for name in NEW_TESTS:
            if not re.search(r'^'+re.escape(name)+r'\s+\([^\n]+\)\s+\.\.\.\s+ok\s*$',txt,re.M):issues.append('New test PASS not found in current log: '+name)
    except (OSError,ValueError,KeyError) as e:issues.append('Missing or invalid current log: '+str(e))
    source_hashes=new.get('executed_source_hashes',{})
    for name in ['config/design.json','scripts/corrective_actions.py','tests/test_corrective_actions.py','scripts/run_ci.py','scripts/audit_acceptance.py','tests/test_audit_acceptance.py','scripts/package_project.py']:
        if name not in source_hashes and name not in new.get('input_hashes',{}):issues.append('Missing executed-source provenance: '+name)
    for name,digest in {**new.get('input_hashes',{}),**source_hashes}.items():
        try:
            p=within(root,name)
            if sha(p)!=digest:issues.append('Source changed since CI: '+name)
        except (OSError,ValueError):issues.append('Missing/invalid source path: '+name)
    return {'baseline_pass_count':len(passed),'preserved_pass_count':len(passed)-len(missing)-len(regressed),'missing_ids':missing,'regressed_ids':regressed,'issues':issues,'digital_regression_pass':not issues,'engineering_release':new.get('engineering_release'),'physical_qualification_pass':new.get('physical_qualification_pass'),'blocked_ids':sorted(k for k,s in statuses.items() if s=='BLOCKED')}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--baseline',type=Path);p.add_argument('--current',type=Path);a=p.parse_args()
    result=check(a.root,a.baseline or a.root/'results/v1_ci_baseline.json',a.current or a.root/'results/ci_summary.json')
    (a.root/'results/v2_regression_gate.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));raise SystemExit(0 if result['digital_regression_pass'] else 1)
