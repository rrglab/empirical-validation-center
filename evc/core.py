import hashlib
import json
import math
from pathlib import Path

from .metadata_invariance import evaluate_metadata_invariance
from .verifier_audit import evaluate_verifier_audit

STATUSES = ('documented_good', 'documented_better', 'documented_insufficient', 'insufficient_evidence')


def wilson_lower(successes: int, total: int, z: float = 1.96) -> float:
    if total <= 0:
        return 0.0
    p = successes / total
    d = 1 + z*z/total
    return (p + z*z/(2*total) - z*math.sqrt((p*(1-p) + z*z/(4*total))/total))/d


def canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def evaluate(protocol: dict, evidence: dict) -> dict:
    required = {'protocol_id', 'outcome', 'min_success_rate', 'min_samples', 'max_critical_failures'}
    if not required.issubset(protocol):
        raise ValueError('Missing protocol fields')
    if not 0 <= protocol['min_success_rate'] <= 1 or protocol['min_samples'] < 1:
        raise ValueError('Invalid protocol thresholds')
    observations = evidence.get('observations', [])
    if not isinstance(observations, list):
        raise ValueError('observations must be list')
    ids = [x.get('id') for x in observations]
    if any(not x for x in ids) or len(set(ids)) != len(ids):
        raise ValueError('Each observation requires unique id')
    if any(type(x.get('success')) is not bool or type(x.get('critical_failure')) is not bool for x in observations):
        raise ValueError('Each observation requires boolean success and critical_failure')
    n = len(observations)
    successes = sum(x['success'] for x in observations)
    critical = sum(x['critical_failure'] for x in observations)
    lower = wilson_lower(successes, n)
    status = 'insufficient_evidence'
    reasons = []
    if evidence.get('protocol_hash') != canonical_hash(protocol):
        reasons.append('Protocol hash mismatch or absent')
    if not evidence.get('independent_evaluator'):
        reasons.append('Independent evaluator not identified')
    if not evidence.get('data_provenance'):
        reasons.append('Data provenance missing')
    if not evidence.get('conflicts_disclosed'):
        reasons.append('Conflict-of-interest disclosure missing')
    if n < protocol['min_samples']:
        reasons.append('Insufficient sample size')
    if not reasons:
        if critical > protocol['max_critical_failures'] or (n and successes/n < protocol['min_success_rate']):
            status = 'documented_insufficient'
        elif lower >= protocol['min_success_rate']:
            status = 'documented_good'
        else:
            reasons.append('Confidence lower bound does not meet threshold')

    result = {'status': status, 'protocol_id': protocol['protocol_id'], 'n': n,
              'successes': successes, 'critical_failures': critical,
              'observed_success_rate': successes/n if n else None,
              'wilson_95_lower': lower, 'reasons': reasons,
              'protocol_sha256': canonical_hash(protocol), 'evidence_sha256': canonical_hash(evidence),
              'scope': protocol['outcome'], 'note': 'No general certification outside defined scope'}

    if 'metadata_invariance' in protocol:
        metadata_result = evaluate_metadata_invariance(protocol, evidence)
        result['metadata_invariance'] = metadata_result
        if metadata_result['status'] != 'metadata_invariant':
            if result['status'] == 'documented_good':
                result['status'] = 'insufficient_evidence'
            result['reasons'].append(
                'Metadata-invariance gate failed: '
                + metadata_result['status']
            )
    if 'verifier_audit' in protocol:
        audit_result = evaluate_verifier_audit(protocol, evidence)
        result['verifier_audit'] = audit_result
        if audit_result['status'] != 'reference_agreement':
            if result['status'] == 'documented_good':
                result['status'] = 'insufficient_evidence'
            result['reasons'].append('Verifier reference audit failed: ' + audit_result['status'])
    return result


def run(protocol_path, evidence_path, output_path):
    protocol = json.loads(Path(protocol_path).read_text())
    evidence = json.loads(Path(evidence_path).read_text())
    result = evaluate(protocol, evidence)
    Path(output_path).write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    return result
