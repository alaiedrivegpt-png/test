"""Exactly three new corrective-action regression tests; physical gates are separate."""
import copy, hashlib, json, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import corrective_actions as ca

class CorrectiveActionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reference=ROOT/'config/design_v1_reference.json'
        if not reference.exists(): reference=ROOT/'config/design.json'
        assert hashlib.sha256(reference.read_bytes()).hexdigest()=='661e7c8867ebeb7ec83fc6428820558042b8b492b1e8f701d6fec8c219b92828', 'Expected exact frozen v1 design reference'
        cls.cfg=json.loads(reference.read_text())
        cls.library=ca.coupon_library(cls.cfg)
        cls.candidate=json.loads((ROOT/'config/design_v2_candidate.json').read_text())
        assert cls.candidate==ca.nominal_candidate(cls.cfg,cls.library), 'Candidate config must match tested parameters'

    def test_CA01_core_tolerance_and_fixed_rib_geometry(self):
        lo,hi=ca.opening_range(self.cfg)
        self.assertFalse(ca.fit_metrics(self.cfg,self.cfg['bracket']['rib_envelope_mm'],[lo]*4)['pass'])
        for w in (lo,self.cfg['beam']['inner_mm'],hi):
            result=ca.select_coupon(self.cfg,[w]*4,self.library)
            self.assertTrue(result['pass'])
            self.assertAlmostEqual(result['rib_envelope_mm']-result['core_mm'],0.30)
            self.assertGreaterEqual(result['worst_flat_clearance_mm']+1e-9,self.cfg['acceptance']['minimum_core_clearance_mm'])
            self.assertTrue(result['corner_containment'])
        with self.assertRaisesRegex(ValueError,'No single'):
            ca.select_coupon(self.cfg,[lo,hi,lo,hi],self.library)

    def test_CA03_continuous_coupon_coverage(self):
        self.assertFalse(ca.coverage(self.cfg,self.cfg['bracket']['fit_coupon_envelopes_mm'])['pass'])
        self.assertFalse(ca.coverage(self.cfg,ca.coupon_library(self.cfg,0.10))['pass'])
        self.assertTrue(ca.coverage(self.cfg,self.library)['pass'])
        self.assertTrue(set(self.cfg['bracket']['fit_coupon_envelopes_mm'])<=set(self.library))
        self.assertFalse(ca.coverage(self.cfg,self.library[1:-1])['pass'])

    def test_CA04_sleeve_projection_and_fixture_stack(self):
        self.assertFalse(ca.hardware_metrics(self.cfg)['pass'])
        candidate=self.candidate
        self.assertTrue(ca.hardware_metrics(candidate)['pass'])
        p,q=self.cfg['bracket'],candidate['bracket']
        self.assertAlmostEqual(p['plate_thickness_mm']+p['reinforcement_mm'],q['plate_thickness_mm']+q['reinforcement_mm'])
        for key in ('rib_width_mm','rib_embedded_base_mm','rib_start_x_mm','rib_end_x_mm','plug_corner_chamfer_mm','rib_envelope_mm','plug_core_mm'):
            self.assertAlmostEqual(p[key],q[key])
        negative=copy.deepcopy(candidate);negative['anchors']['sleeve_length_mm']=8.5
        self.assertFalse(ca.hardware_metrics(negative)['pass'])
if __name__=='__main__':unittest.main()
