import unittest
from evc.core import evaluate, canonical_hash
import hashlib

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def fixture():
    cases = [dict(id=f"{m}-{i}", stratum=m, artifact_sha256=digest(f"{m}-{i}"),
                  reference_success=i<2)
             for m in ("model-a","model-b") for i in range(4)]
    p = dict(protocol_id="audit", outcome="bounded",min_success_rate=.7,min_samples=20,
             max_critical_failures=0, verifier_audit=dict(
                 evaluator_revision="sha-eval-v1", reference_revision="sha-ref-v1",
                 max_false_accept_rate=0.0,max_false_reject_rate=0.0,
                 min_cases_per_class_per_stratum=2, cases=cases))
    e=dict(protocol_hash=canonical_hash(p), independent_evaluator="eval",data_provenance="synthetic",
           conflicts_disclosed=True, observations=[dict(id=str(i),success=True,critical_failure=False) for i in range(30)],
           verifier_audit=dict(evaluator_id="eval",evaluator_revision="sha-eval-v1",
               reference_id="separate-reference",reference_revision="sha-ref-v1",
               observations=[dict(id=c["id"],artifact_sha256=c["artifact_sha256"],
                                 evaluator_success=c["reference_success"]) for c in cases]))
    return p,e

class AuditTests(unittest.TestCase):
    def test_perfect_reference_controls_allow_current_status(self):
        p,e=fixture(); r=evaluate(p,e)
        self.assertEqual(r["status"],"documented_good")
        self.assertEqual(r.get("verifier_audit",{}).get("status"),"reference_agreement")
    def test_false_acceptance_blocks_apparently_good(self):
        p,e=fixture(); e["verifier_audit"]["observations"][2]["evaluator_success"]=True
        r=evaluate(p,e); self.assertEqual(r["status"],"insufficient_evidence")
        a=r["verifier_audit"]; self.assertEqual(a["status"],"reference_disagreement")
        m=a["by_stratum"]["model-a"]
        self.assertEqual((m["tp"],m["fp"],m["fn"],m["tn"]),(2,1,0,1))
        self.assertEqual(m["false_accept_rate"],.5)
        self.assertAlmostEqual(m["false_discovery_rate"],1/3)
    def test_false_reject_and_strata_not_hidden_by_aggregate(self):
        p,e=fixture(); p["verifier_audit"]["max_false_reject_rate"]=.25
        e["protocol_hash"]=canonical_hash(p);e["verifier_audit"]["observations"][0]["evaluator_success"]=False
        r=evaluate(p,e);self.assertEqual(r["status"],"insufficient_evidence")
        a=r["verifier_audit"];self.assertEqual(a["aggregate"]["false_reject_rate"],.25)
        self.assertEqual(a["by_stratum"]["model-a"]["false_reject_rate"],.5)
    def test_missing_case_blocks(self):
        p,e=fixture();e["verifier_audit"]["observations"].pop()
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_wrong_revision_blocks(self):
        p,e=fixture();e["verifier_audit"]["evaluator_revision"]="changed"
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_same_evaluator_reference_blocks(self):
        p,e=fixture();e["verifier_audit"]["reference_id"]="eval"
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_copied_artifact_and_fake_digest_blocks(self):
        p,e=fixture();e["verifier_audit"]["observations"][0]["artifact_sha256"]=digest("changed")
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_duplicate_or_extra_case_blocks(self):
        p,e=fixture();e["verifier_audit"]["observations"].append(dict(e["verifier_audit"]["observations"][0]))
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_nonboolean_blocks(self):
        p,e=fixture();e["verifier_audit"]["observations"][0]["evaluator_success"]=1
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_missing_class_blocks(self):
        p,e=fixture();p["verifier_audit"]["cases"]=p["verifier_audit"]["cases"][:2]
        e["verifier_audit"]["observations"]=e["verifier_audit"]["observations"][:2]
        e["protocol_hash"]=canonical_hash(p)
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_nan_threshold_blocks(self):
        p,e=fixture();p["verifier_audit"]["max_false_accept_rate"]=float("nan")
        e["protocol_hash"]=canonical_hash(p)
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")
    def test_observed_negative_not_erased(self):
        p,e=fixture();e["observations"][0]["critical_failure"]=True
        e["verifier_audit"]["observations"].pop()
        self.assertEqual(evaluate(p,e)["status"],"documented_insufficient")
    def test_missing_audit_blocks_without_silent_fallback(self):
        p,e=fixture();del e["verifier_audit"]
        self.assertEqual(evaluate(p,e)["status"],"insufficient_evidence")

