"""Development-only dimensional corrective-action screens; never physical acceptance."""
from __future__ import annotations
import argparse, copy, json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EPS = 1e-9
# Assumed, not qualified, manufacturing/measurement bounds (mm).
WIDTH_TOL = 0.05
MEAS_UNCERT = 0.02
MIN_RIB_OVERLAP = 0.01  # diametral geometric overlap, not a retention-force limit
PLATE_TOL = 0.10
RIB_OFFSET = 0.30
TARGET_PLATE = 7.65

def opening_range(cfg):
    b=cfg['beam']
    w=b['outer_mm']-2*b['wall_mm']
    delta=b['outer_tolerance_mm']+2*b['wall_tolerance_mm']
    return w-delta,w+delta

def fit_metrics(cfg,envelope,openings):
    """Conservative flat-width and rounded-corner containment screen."""
    if not openings or any(not math.isfinite(x) or x<=0 for x in openings):
        raise ValueError('finite positive opening measurements required')
    p,b=cfg['bracket'],cfg['beam']
    core=envelope-RIB_OFFSET
    inner=min(openings)-MEAS_UNCERT
    required=cfg['acceptance']['minimum_core_clearance_mm']
    clearance=(inner-(core+WIDTH_TOL))/2
    overlap=envelope-WIDTH_TOL-max(openings)-MEAS_UNCERT
    # Erode the convex rounded opening by required surface clearance; a convex
    # chamfered square is contained if all its vertices are contained.
    radius=b['inner_radius_mm']+b['radius_tolerance_mm']
    half=inner/2-required
    r=max(0,radius-required)
    flat=half-r
    h=(core+WIDTH_TOL)/2
    chamfer=p['plug_corner_chamfer_mm']
    corner_ok=(0<=chamfer<h and 0<=flat and h<=half+EPS and
               math.hypot(max(0,h-flat),max(0,h-chamfer-flat))<=r+EPS)
    return {'core_mm':core,'rib_envelope_mm':envelope,
            'worst_flat_clearance_mm':clearance,'worst_diametral_rib_overlap_mm':overlap,
            'corner_containment':corner_ok,
            'pass':clearance+EPS>=required and overlap+EPS>=MIN_RIB_OVERLAP and corner_ok}

def coverage(cfg,envelopes):
    """Continuous coverage of symmetric openings under stated assumptions."""
    lo,hi=opening_range(cfg)
    clearance=cfg['acceptance']['minimum_core_clearance_mm']
    intervals=sorted((e-RIB_OFFSET+WIDTH_TOL+MEAS_UNCERT+2*clearance,
                      e-WIDTH_TOL-MEAS_UNCERT-MIN_RIB_OVERLAP) for e in envelopes)
    cursor=lo; gaps=[]
    for left,right in intervals:
        if right<cursor-EPS or right<left-EPS: continue
        if left>hi+EPS: break
        if left>cursor+EPS: gaps.append([cursor,min(left,hi)])
        cursor=max(cursor,right)
        if cursor>=hi-EPS: break
    if cursor<hi-EPS:gaps.append([cursor,hi])
    return {'opening_range_mm':[lo,hi],'count':len(envelopes),'gaps_mm':gaps,'pass':not gaps}

def coupon_library(cfg,step=0.05):
    if not math.isfinite(step) or step<=0: raise ValueError('positive coupon step required')
    lo,hi=opening_range(cfg)
    # Cover the opening range using the allowable envelope interval; retain
    # all original nominal coupons as regression anchors.
    offset=WIDTH_TOL+MEAS_UNCERT+MIN_RIB_OVERLAP
    first=math.floor((lo+offset+EPS)/step)
    last=math.ceil((hi+offset-EPS)/step)
    return sorted(set([round(i*step,6) for i in range(first,last+1)]+
                      cfg['bracket']['fit_coupon_envelopes_mm']))

def select_coupon(cfg,openings,envelopes):
    options=[fit_metrics(cfg,e,openings) for e in envelopes]
    eligible=[x for x in options if x['pass']]
    if not eligible: raise ValueError('No single original-style rib/core size fits all measured flats; do not force assembly')
    c=cfg['acceptance']['minimum_core_clearance_mm']
    return max(eligible,key=lambda x:(min(x['worst_flat_clearance_mm']-c,
                          (x['worst_diametral_rib_overlap_mm']-MIN_RIB_OVERLAP)/2),
                          -abs(x['rib_envelope_mm']-cfg['bracket']['rib_envelope_mm'])))

def hardware_metrics(cfg,plate=None):
    p,a=cfg['bracket'],cfg['anchors']
    if plate is None: plate=p['plate_thickness_mm']
    sleeve_min=a['sleeve_length_mm']-a['sleeve_length_tolerance_mm']
    projection=sleeve_min-(plate+PLATE_TOL)
    fixture=a['sleeve_length_mm']+a['sleeve_length_tolerance_mm']+a['washer_thickness_mm']+a['washer_thickness_tolerance_mm']
    return {'plate_mm':plate,'assumed_plate_tolerance_mm':PLATE_TOL,
            'minimum_projection_mm':projection,'maximum_fixture_stack_mm':fixture,
            'pass':projection+EPS>=a['minimum_sleeve_projection_mm'] and fixture<=a['max_fixture_mm']+EPS}

def nominal_candidate(cfg,envelopes):
    """Nominal assembly candidate only; nonnominal tube profiles need actual CAD inputs."""
    result=copy.deepcopy(cfg); p=result['bracket']; b=result['beam']
    fit=select_coupon(cfg,[b['inner_mm']]*4,envelopes)
    total=p['plate_thickness_mm']+p['reinforcement_mm']
    p.update(plug_core_mm=fit['core_mm'],rib_envelope_mm=fit['rib_envelope_mm'],
             plate_thickness_mm=TARGET_PLATE,reinforcement_mm=round(total-TARGET_PLATE,8),
             fit_coupon_envelopes_mm=envelopes)
    return result

def evaluate(cfg,step=0.05):
    lo,hi=opening_range(cfg); old=cfg['bracket']['fit_coupon_envelopes_mm']
    library=coupon_library(cfg,step)
    edges=[]
    for w in (lo,hi):
        try:edges.append({'opening_mm':w,**select_coupon(cfg,[w]*4,library)})
        except ValueError as e:edges.append({'opening_mm':w,'pass':False,'reason':str(e)})
    return {'assumptions':{'width_tolerance_mm':WIDTH_TOL,'measurement_uncertainty_mm':MEAS_UNCERT,
                           'geometric_rib_overlap_mm':MIN_RIB_OVERLAP,'fixed_rib_offset_mm':RIB_OFFSET},
            'baseline':{'CA01':fit_metrics(cfg,cfg['bracket']['rib_envelope_mm'],[lo]*4),
                        'CA03':coverage(cfg,old),'CA04':hardware_metrics(cfg)},
            'candidate':{'CA01':{'pass':all(x['pass'] for x in edges),'extremes':edges},
                         'CA03':coverage(cfg,library),'CA04':hardware_metrics(cfg,TARGET_PLATE)},
            'coupon_envelopes_mm':library,'physical_qualification':False}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=ROOT)
    ap.add_argument('--config',type=Path,help='Explicit design configuration; default is frozen v1 reference when present')
    ap.add_argument('--step',type=float,default=0.05)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--candidate-output',type=Path)
    args=ap.parse_args();ref=args.root/'config/design_v1_reference.json'
    cfg=json.loads((args.config or (ref if ref.exists() else args.root/'config/design.json')).read_text())
    report=evaluate(cfg,args.step)
    if args.output:args.output.write_text(json.dumps(report,indent=2)+'\n')
    if args.candidate_output:args.candidate_output.write_text(json.dumps(nominal_candidate(cfg,report['coupon_envelopes_mm']),indent=2)+'\n')
    print(json.dumps(report,indent=2))
    return 0 if all(x['pass'] for x in report['candidate'].values()) else 1
if __name__=='__main__':raise SystemExit(main())
