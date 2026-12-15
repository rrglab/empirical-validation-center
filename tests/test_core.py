import unittest
from evc.core import evaluate, canonical_hash

P = dict(protocol_id='synthetic-01', outcome='Exact task completion on synthetic cases', min_success_rate=.8, min_samples=20, max_critical_failures=0)

def ev(successes=20, n=20, critical=False):
    return dict(protocol_hash=canonical_hash(P), independent_evaluator='independent test evaluator', data_provenance='synthetic seeded cases', conflicts_disclosed=True,
                observations=[dict(id=str(i), success=i<successes, critical_failure=critical and i==0) for i in range(n)])

class CoreTests(unittest.TestCase):
    def test_good(self): self.assertEqual(evaluate(P,ev(30,30))['status'],'documented_good')
    def test_bad(self): self.assertEqual(evaluate(P,ev(10,20))['status'],'documented_insufficient')
    def test_critical(self): self.assertEqual(evaluate(P,ev(20,20,True))['status'],'documented_insufficient')
    def test_no_independence(self):
        e=ev(); e['independent_evaluator']=''; self.assertEqual(evaluate(P,e)['status'],'insufficient_evidence')
    def test_wrong_protocol(self):
        e=ev(); e['protocol_hash']='bad'; self.assertEqual(evaluate(P,e)['status'],'insufficient_evidence')
    def test_small_sample(self): self.assertEqual(evaluate(P,ev(3,3))['status'],'insufficient_evidence')
    def test_duplicate_ids(self):
        e=ev(); e['observations'][1]['id']='0'
        with self.assertRaises(ValueError): evaluate(P,e)
    def test_missing_conflicts(self):
        e=ev(); e['conflicts_disclosed']=False; self.assertEqual(evaluate(P,e)['status'],'insufficient_evidence')

if __name__=='__main__': unittest.main()
