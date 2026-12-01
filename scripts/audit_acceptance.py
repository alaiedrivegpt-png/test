"""Evidence-bound development gates. No digital result substitutes for physical tests."""
from __future__ import annotations
import math
from pathlib import Path
from urllib.parse import urlsplit
from ci_support import validate_record, sha256, project_path

def number(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def bound_record(root, record):
    status,msg=validate_record(root,record)
    if status!='PASS': return status,msg
    if record.get('design_sha256')!=sha256(Path(root)/'config/design.json'):
        return 'BLOCKED','Evidence is not bound to the current active design.'
    if not all(project_path(root,p).stat().st_size>0 for p in record['evidence_files']):
        return 'BLOCKED','Evidence file is empty.'
    return 'PASS','Design-bound evidence present; authenticity requires human review.'

def opening_status(cfg, value):
    if value is None: return 'BLOCKED','Both actual tube ends must be measured.'
    if not isinstance(value,list) or len(value)!=2 or any(not isinstance(r,list) or len(r)!=2 for r in value):
        return 'FAIL','Expected two orthogonal flat measurements at each end.'
    flats=[x for r in value for x in r]
    if not all(number(x) and x>0 for x in flats):
        return 'FAIL','All four opening measurements must be finite and positive.'
    p=cfg['bracket']; minimum=cfg['acceptance']['minimum_core_clearance_mm']
    if min(flats)-p['plug_core_mm']<2*minimum-1e-9:
        return 'FAIL','Measured opening cannot provide the required core clearance.'
    if max(flats)>=p['rib_envelope_mm']:
        return 'FAIL','Active rib envelope does not interfere with every measured flat.'
    return 'PASS','Measured flat dimensions are compatible with nominal active plug; actual corners and print still need qualification.'

def measured_fit_status(root,cfg,physical):
    s,m=opening_status(cfg,physical.get('tube_openings_both_ends_mm'))
    if s!='PASS':return s,m
    r=physical.get('selected_fit_coupon')
    s,m=bound_record(root,r)
    if s!='PASS':return s,m
    p=cfg['bracket']; tol=cfg['acceptance']['dimension_tolerance_mm']
    for key in ('core_mm','rib_envelope_mm'):
        expected=p['plug_core_mm' if key=='core_mm' else key]
        if not number(r.get(key)) or abs(r[key]-expected)>tol:
            return 'FAIL','Selected coupon dimensions do not match active bracket configuration.'
    ends=r.get('actual_end_fit')
    if not isinstance(ends,list) or len(ends)!=2:
        return 'BLOCKED','Both manufactured end profiles require measured clearances, including corners.'
    for e in ends:
        if not isinstance(e,dict) or not number(e.get('minimum_core_clearance_mm')) or not number(e.get('minimum_rib_overlap_mm')) or e.get('corners_and_full_engagement_checked') is not True:
            return 'BLOCKED','Incomplete actual profile/engagement evidence.'
        if e['minimum_core_clearance_mm']<cfg['acceptance']['minimum_core_clearance_mm'] or e['minimum_rib_overlap_mm']<=0:
            return 'FAIL','Actual manufactured fit does not meet clearance/interference criteria.'
    return 'PASS','Measured-lot fit is documented for current active geometry; not universal catalogue interchangeability.'

def press_fit_status(root,cfg,physical):
    s,m=measured_fit_status(root,cfg,physical)
    if s!='PASS':return s,m
    r=physical.get('press_fit_insertion_and_retention')
    s,m=bound_record(root,r)
    if s!='PASS':return s,m
    plan=r.get('approved_plan')
    ends=r.get('ends')
    if not isinstance(plan,dict) or not all(number(plan.get(k)) and plan[k]>0 for k in ('max_insertion_force_N','min_retention_force_N')) or not plan.get('approved_by'):
        return 'BLOCKED','A competent reviewer must approve quantitative insertion and retention limits.'
    if not isinstance(ends,list) or len(ends)!=2:
        return 'BLOCKED','Full-length insertion and retention measurements required for both ends.'
    for e in ends:
        if not isinstance(e,dict) or not all(number(e.get(k)) for k in ('insertion_force_N','retention_force_N')) or e.get('full_engagement') is not True or not isinstance(e.get('damage'),bool):
            return 'BLOCKED','Incomplete full-length press-fit observations.'
        if e['insertion_force_N']<0 or e['insertion_force_N']>plan['max_insertion_force_N'] or e['retention_force_N']<plan['min_retention_force_N'] or e['damage']:
            return 'FAIL','Measured insertion, retention or damage exceeds approved plan limits.'
    return 'PASS','Both full-length fits meet recorded approved limits; sustained qualification remains separate.'

def proof_status(root,cfg,r):
    s,m=bound_record(root,r)
    if s!='PASS':return s,m
    if not number(r.get('load_N')) or r['load_N']<30:
        return 'FAIL','Proof load must be at least 30 N.'
    plan=r.get('approved_plan'); cases=r.get('cases')
    if not isinstance(plan,dict) or not plan.get('approved_by') or plan.get('scope_reviewed') is not True or not all(number(plan.get(k)) and plan[k]>0 for k in ('min_duration_s','max_residual_mm')):
        return 'BLOCKED','Approved test plan with coverage, duration and residual limits is required.'
    required=plan.get('required_cases')
    if not isinstance(required,list) or not required or not all(isinstance(x,str) and x.strip() for x in required) or len(set(required))!=len(required):
        return 'BLOCKED','Approved plan must enumerate distinct test cases.'
    if not isinstance(cases,list) or not all(isinstance(c,dict) for c in cases):
        return 'BLOCKED','Measured proof and service cases are required.'
    by_id={c.get('id'):c for c in cases if isinstance(c.get('id'),str)}
    if len(by_id)!=len(cases) or not set(required)<=set(by_id):
        return 'BLOCKED','Missing or duplicate required loading cases.'
    for key in required:
        c=by_id[key]
        if not all(number(c.get(k)) for k in ('proof_load_N','duration_s','residual_mm','service_load_N','service_displacement_mm','station_mm')) or not isinstance(c.get('direction'),str) or not c['direction'].strip() or not isinstance(c.get('damage'),bool):
            return 'BLOCKED','Incomplete case measurements.'
        if c['proof_load_N']<30 or c['duration_s']<plan['min_duration_s'] or not 0<=c['residual_mm']<=plan['max_residual_mm'] or c['service_load_N']<cfg['loads']['service_force_N'] or not 0<=c['service_displacement_mm']<=cfg['acceptance']['max_displacement_mm'] or not 0<=c['station_mm']<=cfg['beam']['length_mm'] or c['damage']:
            return 'FAIL','Proof or service measurement violates an acceptance criterion.'
    return 'PASS','Measured cases satisfy approved plan and service displacement gate; human review of scope and authenticity required.'

def bom_issues(root, cfg, rows, require_evidence=True):
    issues=[]; p=cfg['bracket']; a=cfg['anchors']; b=cfg['beam']
    expected={'B01':(b['catalogue_id'],1),'B02':(None,None),'B03':(a['catalogue_id'],a['quantity']),'B04':(a['sleeve_catalogue_id'],a['quantity']),'B05':(a['retention_washer_catalogue_id'],a['quantity'])}
    purchased=[r for r in rows if r.get('category')=='purchased']
    ids=[r.get('item_id') for r in purchased]
    if set(ids)!=set(expected) or len(ids)!=len(expected):issues.append('Purchased IDs must match all five configured BOM components exactly once.')
    for r in purchased:
        key=r.get('item_id'); prefix=str(key)+': '
        for k in ('supplier','part_number','purchase_url','currency','unit_price','quantity_used','purchase_quantity','catalogue_evidence','notes'):
            if not str(r.get(k,'')).strip():issues.append(prefix+'missing '+k)
        part,qty=expected.get(key,(None,None))
        if part and r.get('part_number')!=part:issues.append(prefix+'catalogue ID differs from design')
        if key=='B02' and r.get('part_number')!='IDS 3449 / IDF 17558':issues.append(prefix+'filament catalogue identity differs from retained evidence')
        try:
            u=urlsplit(r.get('purchase_url',''))
            if u.scheme!='https' or not u.hostname or u.username or u.password:issues.append(prefix+'invalid purchase URL')
            used,buy,price,cost=map(float,[r['quantity_used'],r['purchase_quantity'],r['unit_price'],r['purchase_cost']])
            if not all(math.isfinite(x) and x>0 for x in (used,buy,price,cost)) or not buy.is_integer() or (key!='B02' and buy<used) or (key=='B02' and buy*1000<used) or abs(cost-buy*price)>1e-5 or (qty is not None and used!=qty):issues.append(prefix+'invalid quantity or cost arithmetic')
        except (KeyError,ValueError,TypeError):issues.append(prefix+'invalid quantity, price or URL')
        if require_evidence:
            for name in r.get('catalogue_evidence','').split(';'):
                try:
                    q=project_path(root,name.strip())
                    if not q.is_file() or q.stat().st_size==0:issues.append(prefix+'missing catalogue evidence '+name)
                except (ValueError,OSError):issues.append(prefix+'invalid catalogue evidence path')
    return issues
