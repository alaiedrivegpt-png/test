"""Independent OCCT profile checks; not a substitute for delivered assembly CAD/FEM."""
import argparse, json, sys
from pathlib import Path
import cadquery as cq
import OCP
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from corrective_actions import (opening_range, coupon_library, select_coupon,
                                WIDTH_TOL, MEAS_UNCERT, RIB_OFFSET)
ROOT=Path(__file__).resolve().parents[1]

def boolean(a,b,op):
    operation=op(a.wrapped,b.wrapped);operation.Build()
    if not operation.IsDone():raise RuntimeError('OCCT boolean failed')
    return cq.Shape.cast(operation.Shape())
def volume(shape):return sum(s.Volume() for s in shape.Solids())
def common(a,b):return boolean(a,b,BRepAlgoAPI_Common)
def cut(a,b):return boolean(a,b,BRepAlgoAPI_Cut)
def distance(a,b):
    op=BRepExtrema_DistShapeShape(a.wrapped,b.wrapped);op.Perform()
    if not op.IsDone():raise RuntimeError('OCCT distance failed')
    return op.Value()
def core_shape(width,chamfer,length):
    h=width/2;c=chamfer
    poly=[(-h+c,-h),(h-c,-h),(h,-h+c),(h,h-c),(h-c,h),(-h+c,h),(-h,h-c),(-h,-h+c)]
    return cq.Workplane('YZ').polyline(poly).close().extrude(length).val()
def tube_shape(width,wall,ro,ri,length):
    outer=cq.Workplane('YZ').rect(width+2*wall,width+2*wall).extrude(length).edges('|X').fillet(ro).val()
    inner=cq.Workplane('YZ',origin=(-1,0,0)).rect(width,width).extrude(length+2).edges('|X').fillet(ri).val()
    return cut(outer,inner)
def printed_shape(core_width,envelope,cfg):
    p=cfg['bracket'];core=core_shape(core_width,p['plug_corner_chamfer_mm'],p['engagement_mm'])
    h=core_width/2-p['rib_embedded_base_mm'];w=p['rib_width_mm']/2
    x=p['rib_start_x_mm']-cfg['assembly']['beam_start_x_mm'];L=p['rib_end_x_mm']-p['rib_start_x_mm']
    r=cq.Workplane('YZ',origin=(x,0,0)).polyline([(h,-w),(envelope/2,0),(h,w)]).close().extrude(L).val()
    printed=core
    for angle in (0,90,180,270):printed=printed.fuse(r.rotate((0,0,0),(1,0,0),angle))
    return core,printed,cut(printed,core)
def run(cfg):
    p,b=cfg['bracket'],cfg['beam'];ac=cfg['acceptance'];v_tol=ac['geometry_volume_tolerance_mm3'];min_clear=ac['minimum_core_clearance_mm'];L=p['engagement_mm']
    lib=coupon_library(cfg);lo,hi=opening_range(cfg);rows=[]
    ri=b['inner_radius_mm']+b['radius_tolerance_mm'];ro=b['outer_radius_mm'];wall=b['wall_mm']
    for label,w in [('minimum',lo),('nominal',b['inner_mm']),('maximum',hi)]:
        fit=select_coupon(cfg,[w]*4,lib)
        tight=tube_shape(w-MEAS_UNCERT,wall,ro,ri,L)
        core=core_shape(fit['core_mm']+WIDTH_TOL,p['plug_corner_chamfer_mm'],L)
        cv=volume(common(core,tight));clear=distance(core,tight)
        # Opposite tolerance extreme: smallest printed rib, largest opening.
        loose=tube_shape(w+MEAS_UNCERT,wall,ro,ri,L)
        small,printed,ribs=printed_shape(fit['core_mm']-WIDTH_TOL,fit['rib_envelope_mm']-WIDTH_TOL,cfg)
        overlap=common(printed,loose);iv=volume(overlap);prohibited=volume(cut(overlap,ribs));small_cv=volume(common(small,loose))
        rows.append({'profile':label,'opening_mm':w,'nominal_core_mm':fit['core_mm'],'nominal_rib_envelope_mm':fit['rib_envelope_mm'],
                     'oversize_core_intersection_mm3':cv,'oversize_core_clearance_mm':clear,
                     'undersize_printed_rib_intersection_mm3':iv,'prohibited_intersection_mm3':prohibited,
                     'undersize_core_intersection_mm3':small_cv,
                     'pass':cv<=v_tol and clear+1e-8>=min_clear and iv>v_tol and prohibited<=v_tol and small_cv<=v_tol})
    baseline=tube_shape(lo-MEAS_UNCERT,wall,ro,ri,L)
    old=core_shape(p['plug_core_mm'],p['plug_corner_chamfer_mm'],L)
    negative=volume(common(old,baseline))
    result={'cadquery':cq.__version__,'OCP':OCP.__version__,'checks':rows,
            'negative_control':{'v1_core_collision_mm3':negative,'pass':negative>v_tol},
            'scope':'Constructed straight engagement profiles with original triangular ribs; not actual delivered full assembly or root fillet. Physical fit not established.',
            'physical_qualification':False}
    result['pass']=all(x['pass'] for x in rows) and result['negative_control']['pass'];return result
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--config',type=Path,default=ROOT/'config/design_v1_reference.json');ap.add_argument('--output',type=Path,default=ROOT/'results/v2_kernel_checks.json');a=ap.parse_args()
    r=run(json.loads(a.config.read_text()));a.output.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));sys.exit(0 if r['pass'] else 1)
