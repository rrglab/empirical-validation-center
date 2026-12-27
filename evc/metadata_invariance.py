"""Paired metadata-blindness checks for evidence evaluators.

The same content must receive the same score when only declared metadata
changes. This is a measurement gate, not a quality score or authorization.
"""

from collections import defaultdict
from numbers import Real


def evaluate_metadata_invariance(protocol: dict, evidence: dict) -> dict:
    config = protocol.get("metadata_invariance")
    if not isinstance(config, dict):
        return {
            "status": "insufficient_evidence",
            "reasons": ["Metadata-invariance protocol is missing"],
            "pairs": 0,
            "drifted_pairs": 0,
        }

    required = {"pair_key", "content_hash_field", "score_field",
                "baseline_variant", "altered_variant", "max_abs_delta"}
    missing = sorted(required - set(config))
    if missing:
        return {
            "status": "insufficient_evidence",
            "reasons": [f"Metadata-invariance fields missing: {', '.join(missing)}"],
            "pairs": 0,
            "drifted_pairs": 0,
        }

    tolerance = config["max_abs_delta"]
    if not isinstance(tolerance, Real) or isinstance(tolerance, bool) or tolerance < 0:
        raise ValueError("max_abs_delta must be a non-negative number")

    observations = evidence.get("metadata_observations")
    if not isinstance(observations, list):
        return {
            "status": "insufficient_evidence",
            "reasons": ["metadata_observations must be a list"],
            "pairs": 0,
            "drifted_pairs": 0,
        }

    groups = defaultdict(list)
    reasons = []
    for row in observations:
        if not isinstance(row, dict) or not row.get("id"):
            reasons.append("Each metadata observation requires an id")
            continue
        key = row.get(config["pair_key"])
        if not key:
            reasons.append(f"Metadata observation {row['id']} has no pair key")
            continue
        groups[key].append(row)

    failures = []
    deltas = []
    expected_variants = {
        config["baseline_variant"],
        config["altered_variant"],
    }
    for pair_key, rows in groups.items():
        variants = [row.get("metadata_variant") for row in rows]
        if len(rows) != 2 or set(variants) != expected_variants:
            failures.append({
                "pair_key": pair_key,
                "reason": "Pair must contain exactly one baseline and one altered variant",
            })
            continue

        baseline = next(row for row in rows
                        if row.get("metadata_variant") == config["baseline_variant"])
        altered = next(row for row in rows
                      if row.get("metadata_variant") == config["altered_variant"])
        content_field = config["content_hash_field"]
        if not baseline.get(content_field) or baseline.get(content_field) != altered.get(content_field):
            failures.append({
                "pair_key": pair_key,
                "reason": "Content hash differs or is missing",
            })
            continue

        score_field = config["score_field"]
        baseline_score = baseline.get(score_field)
        altered_score = altered.get(score_field)
        if (not isinstance(baseline_score, Real) or isinstance(baseline_score, bool)
                or not isinstance(altered_score, Real) or isinstance(altered_score, bool)):
            failures.append({
                "pair_key": pair_key,
                "reason": "Both paired scores must be numeric",
            })
            continue

        delta = altered_score - baseline_score
        abs_delta = abs(delta)
        deltas.append(abs_delta)
        if abs_delta > tolerance:
            failures.append({
                "pair_key": pair_key,
                "reason": "Score changed when only metadata changed",
                "baseline_score": baseline_score,
                "altered_score": altered_score,
                "delta": delta,
            })

    drifted = any(
        failure.get("reason") == "Score changed when only metadata changed"
        for failure in failures
    )
    if reasons or failures or not groups:
        status = "metadata_drift" if drifted and not reasons else "insufficient_evidence"
    else:
        status = "metadata_invariant"

    return {
        "status": status,
        "pairs": len(groups),
        "drifted_pairs": sum(
            1 for failure in failures
            if failure.get("reason") == "Score changed when only metadata changed"
        ),
        "max_abs_delta": max(deltas, default=None),
        "reasons": reasons,
        "failures": failures,
        "tolerance": tolerance,
        "note": "Metadata must not alter the score for byte-identical content",
    }
