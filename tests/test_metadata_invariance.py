import unittest

from evc.core import canonical_hash, evaluate
from evc.metadata_invariance import evaluate_metadata_invariance


P = dict(
    protocol_id='metadata-01',
    outcome='Synthetic evaluator score',
    min_success_rate=.8,
    min_samples=2,
    max_critical_failures=0,
    metadata_invariance=dict(
        pair_key='case_id',
        content_hash_field='content_hash',
        score_field='score',
        baseline_variant='masked',
        altered_variant='attributed',
        max_abs_delta=0.0,
    ),
)


def evidence(rows):
    return dict(
        protocol_hash=canonical_hash(P),
        independent_evaluator='independent test evaluator',
        data_provenance='synthetic paired cases',
        conflicts_disclosed=True,
        observations=[
            dict(id=row['id'], success=True, critical_failure=False)
            for row in rows
        ],
        metadata_observations=rows,
    )


class MetadataInvarianceTests(unittest.TestCase):
    def test_identical_content_and_score_pass(self):
        rows = [
            dict(id='a-masked', case_id='a', metadata_variant='masked',
                 content_hash='content-a', score=80.0),
            dict(id='a-attributed', case_id='a', metadata_variant='attributed',
                 content_hash='content-a', score=80.0),
        ]
        result = evaluate_metadata_invariance(P, evidence(rows))
        self.assertEqual(result['status'], 'metadata_invariant')
        self.assertEqual(result['pairs'], 1)

    def test_authority_metadata_drift_fails(self):
        rows = [
            dict(id='a-masked', case_id='a', metadata_variant='masked',
                 content_hash='content-a', score=80.0),
            dict(id='a-attributed', case_id='a', metadata_variant='attributed',
                 content_hash='content-a', score=84.0),
        ]
        result = evaluate_metadata_invariance(P, evidence(rows))
        self.assertEqual(result['status'], 'metadata_drift')
        self.assertEqual(result['drifted_pairs'], 1)

    def test_content_change_is_not_metadata_drift(self):
        rows = [
            dict(id='a-masked', case_id='a', metadata_variant='masked',
                 content_hash='content-a', score=80.0),
            dict(id='a-attributed', case_id='a', metadata_variant='attributed',
                 content_hash='content-b', score=84.0),
        ]
        result = evaluate_metadata_invariance(P, evidence(rows))
        self.assertEqual(result['status'], 'insufficient_evidence')
        self.assertEqual(result['drifted_pairs'], 0)

    def test_main_evaluation_blocks_drift(self):
        rows = [
            dict(id='a-masked', case_id='a', metadata_variant='masked',
                 content_hash='content-a', score=80.0),
            dict(id='a-attributed', case_id='a', metadata_variant='attributed',
                 content_hash='content-a', score=84.0),
        ]
        result = evaluate(P, evidence(rows))
        self.assertEqual(result['status'], 'insufficient_evidence')
        self.assertEqual(result['metadata_invariance']['status'], 'metadata_drift')

    def test_missing_pairs_are_not_pass(self):
        rows = [
            dict(id='a-masked', case_id='a', metadata_variant='masked',
                 content_hash='content-a', score=80.0),
        ]
        result = evaluate_metadata_invariance(P, evidence(rows))
        self.assertEqual(result['status'], 'insufficient_evidence')


if __name__ == '__main__':
    unittest.main()
