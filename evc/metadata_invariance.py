"""Paired metadata-blindness checks for evidence evaluators.

The same content must receive the same score when only declared metadata
changes. This is a measurement gate, not a quality score or authorization.
"""

from collections import defaultdict
from numbers import Real
from math import isfinite


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _finite(value):
    if not isinstance(value, Real) or isinstance(value, bool):
        return False
    try:
        return isfinite(value)
    except (OverflowError, TypeError, ValueError):
        return False


def _invalid(reason):
    return {"status": "insufficient_evidence", "reasons": [reason],
            "pairs": 0, "drifted_pairs": 0}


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
    if not _finite(tolerance) or tolerance < 0:
        return _invalid("max_abs_delta must be a finite non-negative number")
    fields = [config[k] for k in ("pair_key", "content_hash_field", "score_field")]
    if (not all(_text(field) for field in fields)
            or len(set(fields + ["id", "metadata_variant"])) != 5):
        return _invalid("Pair, content hash and score fields must be distinct text fields")
    labels = [config["baseline_variant"], config["altered_variant"]]
    if not all(_text(label) for label in labels) or labels[0] == labels[1]:
        return _invalid("Two distinct nonempty variant labels required")
    min_pairs = config.get("min_pairs", 1)
    if type(min_pairs) is not int or min_pairs < 1:
        return _invalid("min_pairs must be a positive integer")
    required_keys = config.get("required_pair_keys")
    if "required_pair_keys" in config and (
            not isinstance(required_keys, list)
            or not all(_text(key) for key in required_keys)
            or len(set(required_keys)) != len(required_keys)
            or len(required_keys) < min_pairs):
        return _invalid("required_pair_keys must declare distinct nonempty keys")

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
    seen_ids = set()
    for row in observations:
        if not isinstance(row, dict) or not _text(row.get("id")):
            reasons.append("Each metadata observation requires a text id")
            continue
        if row["id"] in seen_ids:
            reasons.append("Duplicate metadata observation id")
            continue
        seen_ids.add(row["id"])
        key = row.get(config["pair_key"])
        if not _text(key):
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
        if len(rows) != 2 or not all(_text(v) for v in variants) or set(variants) != expected_variants:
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
        if (not _text(baseline.get(content_field))
                or not _text(altered.get(content_field))
                or baseline.get(content_field) != altered.get(content_field)):
            failures.append({
                "pair_key": pair_key,
                "reason": "Content hash differs or is missing",
            })
            continue

        score_field = config["score_field"]
        baseline_score = baseline.get(score_field)
        altered_score = altered.get(score_field)
        if not _finite(baseline_score) or not _finite(altered_score):
            failures.append({
                "pair_key": pair_key,
                "reason": "Both paired scores must be finite numbers",
            })
            continue

        delta = altered_score - baseline_score
        abs_delta = abs(delta)
        if not _finite(abs_delta):
            failures.append({"pair_key": pair_key, "reason": "Score difference is not finite"})
            continue
        deltas.append(abs_delta)
        if abs_delta > tolerance:
            failures.append({
                "pair_key": pair_key,
                "reason": "Score changed when only metadata changed",
                "baseline_score": baseline_score,
                "altered_score": altered_score,
                "delta": delta,
            })

    if len(deltas) < min_pairs:
        reasons.append("Insufficient valid metadata pairs")
    if required_keys is not None and set(groups) != set(required_keys):
        reasons.append("Metadata pairs do not match preregistered keys")
    drifted = any(failure.get("reason") == "Score changed when only metadata changed"
                  for failure in failures)
    invalid = any(failure.get("reason") != "Score changed when only metadata changed"
                  for failure in failures)
    if reasons or invalid:
        status = "insufficient_evidence"
    elif drifted:
        status = "metadata_drift"
    else:
        status = "metadata_invariant"

    return {
        "status": status,
        "pairs": len(groups),
        "valid_pairs": len(deltas),
        "drifted_pairs": sum(
            1 for failure in failures
            if failure.get("reason") == "Score changed when only metadata changed"
        ),
        "max_abs_delta": max(deltas, default=None),
        "reasons": reasons,
        "failures": failures,
        "tolerance": tolerance,
        "note": "Score invariance is assessed against matching submitted content hashes",
    }
