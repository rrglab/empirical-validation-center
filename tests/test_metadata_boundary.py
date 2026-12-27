import copy
import unittest
from evc.core import canonical_hash, evaluate
from evc.metadata_invariance import evaluate_metadata_invariance
from test_metadata_invariance import P, evidence

class MetadataBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.p = copy.deepcopy(P)
        self.rows = [
            dict(id="masked", case_id="a", metadata_variant="masked", content_hash="hash-a", score=80),
            dict(id="attributed", case_id="a", metadata_variant="attributed", content_hash="hash-a", score=80),
        ]

    def check(self, expected="insufficient_evidence"):
        self.assertEqual(evaluate_metadata_invariance(self.p, {"metadata_observations": self.rows})["status"], expected)

    def test_nonfinite_scores(self):
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=value):
                self.rows[1]["score"] = value
                self.check()

    def test_nonfinite_tolerances(self):
        self.rows[1]["score"] = 99
        for value in (float("nan"), float("inf"), -float("inf"), True, -1):
            with self.subTest(value=value):
                self.p["metadata_invariance"]["max_abs_delta"] = value
                self.check()

    def test_unhashable_pair_key(self):
        self.rows[0]["case_id"] = ["a"]
        self.check()

    def test_unhashable_variant(self):
        self.rows[0]["metadata_variant"] = ["masked"]
        self.check()

    def test_untrusted_nontext_digest(self):
        self.rows[0]["content_hash"] = self.rows[1]["content_hash"] = ["hash-a"]
        self.check()

    def test_duplicate_ids(self):
        self.rows[1]["id"] = self.rows[0]["id"]
        self.check()

    def test_equal_variant_labels(self):
        self.p["metadata_invariance"]["altered_variant"] = "masked"
        self.rows[1]["metadata_variant"] = "masked"
        self.check()

    def test_malformed_config(self):
        self.p["metadata_invariance"]["pair_key"] = []
        self.check()

    def test_min_pairs(self):
        self.p["metadata_invariance"]["min_pairs"] = 2
        self.check()

    def test_bad_evidence_remains_bad(self):
        e = evidence(self.rows)
        e["observations"][0]["critical_failure"] = True
        self.rows[1]["score"] = 99
        self.assertEqual(evaluate(self.p, e)["status"], "documented_insufficient")

    def test_real_good_blocked_by_drift(self):
        e = evidence(self.rows)
        e["observations"] = [dict(id=str(i), success=True, critical_failure=False) for i in range(20)]
        self.assertEqual(evaluate(self.p, e)["status"], "documented_good")
        self.rows[1]["score"] = 99
        self.assertEqual(evaluate(self.p, e)["status"], "insufficient_evidence")

    def test_required_pair_keys(self):
        self.p["metadata_invariance"]["required_pair_keys"] = ["a", "b"]
        self.check()

    def test_required_pair_keys_positive(self):
        self.p["metadata_invariance"]["required_pair_keys"] = ["a"]
        self.check("metadata_invariant")

    def test_overflowing_difference(self):
        self.rows[0]["score"] = -1e308
        self.rows[1]["score"] = 1e308
        self.check()

    def test_mixed_drift_and_missing_pair(self):
        self.rows[1]["score"] = 99
        self.rows.append(dict(id="extra", case_id="b", metadata_variant="masked", content_hash="a", score=80))
        self.check()
