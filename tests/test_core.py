import io,json,sys,tempfile,unittest
from pathlib import Path
from infrastructure.core import *
class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_empty(self): self.assertEqual(verdict([]),('ERROR',3))
    def test_precedence(self):
        cs=[check('a',['R'],'FAIL','fail','fix'),check('b',['R'],'PASS','ok')]
        self.assertEqual(verdict(cs),('FAIL',1))
    def test_blocked(self): self.assertEqual(verdict([check('a',['R'],'BLOCKED','missing','fix')]),('BLOCKED',2))
    def test_error(self): self.assertEqual(verdict([check('a',['R'],'ERROR','error','fix')]),('ERROR',3))
    def test_traversal(self):
        with self.assertRaises(ValueError):path(self.root,'../outside')
    def test_missing_executable(self): self.assertEqual(run([str(self.root/'missing')],self.root,io.StringIO())['returncode'],127)
    def test_failed_process(self):
        log=io.StringIO();r=run([sys.executable,'-c',"print('failure');raise SystemExit(9)"],self.root,log)
        self.assertEqual(r['returncode'],9);self.assertIn('failure',log.getvalue())
    def test_missing_physical(self): self.assertEqual(physical(self.root,{'status':'PASS'})[0],'BLOCKED')
    def test_missing_record(self): self.assertEqual(physical(self.root,None)[0],'BLOCKED')
    def test_missing_artifact(self):
        with self.assertRaises(OSError):audit_hashes(self.root,{'missing':'0'*64})
    def test_tampered_artifact(self):
        p=self.root/'a';p.write_text('a');h=sha256(p);p.write_text('b')
        with self.assertRaises(ValueError):audit_hashes(self.root,{'a':h})
    def test_missing_action(self):
        with self.assertRaises(ValueError):check('a',['R'],'FAIL','bad')
    def fixture(self):
        (self.root/'input').write_text('i');(self.root/'artifact').write_text('a')
        return dict(run_id='new',execution_complete=True,input_hashes=hashes(self.root,['input']),artifact_hashes=hashes(self.root,['artifact']),checks=[check('a',['R'],'PASS','ok',evidence=['artifact'])])
    def read(self,d,req=['R']):
        (self.root/'result.json').write_text(json.dumps(d));return read_result(self.root,'result.json',req,['input'],'new')
    def test_positive(self):self.assertEqual(self.read(self.fixture())[0]['status'],'PASS')
    def test_stale(self):
        d=self.fixture();d['run_id']='old'
        with self.assertRaises(ValueError):self.read(d)
    def test_missing_result(self):
        with self.assertRaises(OSError):read_result(self.root,'missing',['R'],['input'],'new')
    def test_coverage(self):
        with self.assertRaises(ValueError):self.read(self.fixture(),['R','Q'])
    def test_incomplete(self):
        d=self.fixture();d['execution_complete']=False
        with self.assertRaises(ValueError):self.read(d)
    def test_mutation(self):
        d=self.fixture();(self.root/'artifact').write_text('changed')
        with self.assertRaises(ValueError):self.read(d)
    def test_unbound_evidence(self):
        d=self.fixture();d['checks'][0]['evidence']=['other']
        with self.assertRaises(ValueError):self.read(d)
