import copy,csv,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from audit_acceptance import *
class AuditAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'config').mkdir()
        self.cfg=json.loads((ROOT/'config/design.json').read_text())
        (self.root/'config/design.json').write_text(json.dumps(self.cfg))
        (self.root/'record.txt').write_text('SYNTHETIC TEST FIXTURE ONLY')
        self.rec=dict(status='PASS',operator='synthetic',date='2026-01-01',evidence_files=['record.txt'],design_sha256=sha256(self.root/'config/design.json'))
    def fit(self):
        p=self.cfg['bracket'];e=dict(minimum_core_clearance_mm=.1,minimum_rib_overlap_mm=.05,corners_and_full_engagement_checked=True)
        return dict(tube_openings_both_ends_mm=[[31.75,31.75]]*2,selected_fit_coupon=dict(self.rec,core_mm=p['plug_core_mm'],rib_envelope_mm=p['rib_envelope_mm'],actual_end_fit=[e,e]))
    def test_missing_and_bad_openings(self):
        for x in (None,[[25,25]]*2,[[33,33]]*2,[[float('inf'),31.75]]*2,[[True,31.75]]*2):
            self.assertNotEqual(opening_status(self.cfg,x)[0],'PASS')
        self.assertEqual(opening_status(self.cfg,[[31.75,31.75]]*2)[0],'PASS')
    def test_fit_requires_current_design_and_matching_coupon(self):
        x=self.fit();self.assertEqual(measured_fit_status(self.root,self.cfg,x)[0],'PASS')
        x['selected_fit_coupon']['core_mm']=30
        self.assertEqual(measured_fit_status(self.root,self.cfg,x)[0],'FAIL')
        x=self.fit();x['selected_fit_coupon']['design_sha256']='stale'
        self.assertEqual(measured_fit_status(self.root,self.cfg,x)[0],'BLOCKED')
    def test_full_fit_requires_actual_corners(self):
        x=self.fit();x['selected_fit_coupon']['actual_end_fit']=[]
        self.assertEqual(measured_fit_status(self.root,self.cfg,x)[0],'BLOCKED')
    def test_press_fit_can_close_only_with_qualified_records(self):
        x=self.fit();self.assertEqual(press_fit_status(self.root,self.cfg,x)[0],'BLOCKED')
        e=dict(insertion_force_N=10,retention_force_N=40,full_engagement=True,damage=False)
        x['press_fit_insertion_and_retention']=dict(self.rec,approved_plan=dict(approved_by='synthetic',max_insertion_force_N=20,min_retention_force_N=30),ends=[e,dict(e)])
        self.assertEqual(press_fit_status(self.root,self.cfg,x)[0],'PASS')
        x['press_fit_insertion_and_retention']['ends'][1]['retention_force_N']=1
        self.assertEqual(press_fit_status(self.root,self.cfg,x)[0],'FAIL')
    def test_proof_needs_cases_and_actual_measurements(self):
        r=dict(self.rec,load_N=30);self.assertEqual(proof_status(self.root,self.cfg,r)[0],'BLOCKED')
        r['approved_plan']=dict(approved_by='synthetic',scope_reviewed=True,min_duration_s=10,max_residual_mm=.1,required_cases=['case'])
        r['cases']=[dict(id='case',proof_load_N=30,duration_s=10,residual_mm=.02,service_load_N=10,service_displacement_mm=.4,station_mm=200,direction='z',damage=False)]
        self.assertEqual(proof_status(self.root,self.cfg,r)[0],'PASS')
        r['cases'][0]['service_displacement_mm']=2
        self.assertEqual(proof_status(self.root,self.cfg,r)[0],'FAIL')
    def test_bom_checks_each_purchased_row(self):
        with (ROOT/'bom.csv').open() as f:rows=list(csv.DictReader(f))
        self.assertEqual(bom_issues(self.root,self.cfg,rows,False),[])
        bad=copy.deepcopy(rows);bad[0]['purchase_url']='';bad[1]['purchase_url']=bad[2]['purchase_url']
        self.assertTrue(bom_issues(self.root,self.cfg,bad,False))
        bad=copy.deepcopy(rows);bad[2]['quantity_used']='3'
        self.assertTrue(bom_issues(self.root,self.cfg,bad,False))
    def test_manifest_consistency_and_explicit_notebook_exclusion(self):
        from package_project import manifest_issues,digest
        q=self.root/'known.txt';q.write_text('known')
        from package_project import static
        hashes={p.relative_to(self.root).as_posix():digest(p) for p in static(self.root)}
        self.assertEqual(manifest_issues(self.root,hashes),[])
        (self.root/'mnist_classifier.ipynb').write_text('unrelated')
        self.assertEqual(manifest_issues(self.root,hashes),[])
        (self.root/'extra.txt').write_text('extra')
        self.assertEqual(manifest_issues(self.root,hashes),['Unmanifested static file: extra.txt'])
        q.write_text('changed')
        self.assertEqual(len(manifest_issues(self.root,hashes)),2)
if __name__=='__main__':unittest.main()
