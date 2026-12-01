"""Re-run the exact v1 analytical calculator on six candidate parameter combinations."""
import argparse, copy, json, sys
from pathlib import Path
import corrective_actions as ca
ROOT=Path(__file__).resolve().parents[1]

def run(root):
    import calculate
    cfg=json.loads((root/'config/design_v1_reference.json').read_text())
    candidate=json.loads((root/'config/design_v2_candidate.json').read_text())
    baseline=calculate.calculate(cfg); old={x['id']:x['status'] for x in baseline['checks']}
    if len(old)!=13 or set(old.values())!={'PASS'}:raise RuntimeError('Unexpected baseline analytical results')
    cases={'nominal':candidate}
    for label,w in zip(['min_opening','max_opening'],ca.opening_range(cfg)):
        c=copy.deepcopy(candidate);f=ca.select_coupon(cfg,[w]*4,c['bracket']['fit_coupon_envelopes_mm'])
        c['bracket'].update(plug_core_mm=f['core_mm'],rib_envelope_mm=f['rib_envelope_mm']);cases[label]=c
    for label,c in list(cases.items()):
        d=copy.deepcopy(c);d['bracket']['plate_thickness_mm']-=ca.PLATE_TOL;cases[label+'_min_plate']=d
    results={}
    for name,c in cases.items():
        r=calculate.calculate(c);st={x['id']:x['status'] for x in r['checks']}
        regressed=[k for k,v in old.items() if v=='PASS' and st.get(k)!='PASS']
        results[name]={'checks':r['checks'],'values':r['values'],'regressed_pass_ids':regressed}
    return {'baseline_calculation_status_matches':True,'cases':results,'physical_qualification':False,
            'pass':all(not r['regressed_pass_ids'] for r in results.values())}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=Path,default=ROOT);args=a.parse_args()
    sys.path.insert(0,str(args.root/'scripts'));r=run(args.root)
    (args.root/'results/v2_analytical_regression.json').write_text(json.dumps(r,indent=2)+'\n')
    for name,c in r['cases'].items():print(name,'PASS',sum(x['status']=='PASS' for x in c['checks']),'of',len(c['checks']),'regressions',c['regressed_pass_ids'])
    raise SystemExit(0 if r['pass'] else 1)
