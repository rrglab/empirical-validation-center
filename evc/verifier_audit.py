"""Bounded, frozen verifier reference-control audit (not oracle certification)."""
from collections import defaultdict
from math import isfinite
from numbers import Real
import re

def _text(x):
    return isinstance(x, str) and bool(x.strip())

def _digest(x):
    return isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x) is not None

def _rate(x):
    try:
        return isinstance(x, Real) and not isinstance(x, bool) and isfinite(x) and 0 <= x <= 1
    except (ValueError, TypeError, OverflowError):
        return False

def _invalid(reason):
    return {"status":"insufficient_evidence","reasons":[reason],
            "by_stratum":{}, "aggregate":None}

def _metrics(counts):
    tp, fp, fn, tn = (counts[k] for k in ("tp","fp","fn","tn"))
    def ratio(a,b):
        return a/b if b else None
    return {**counts, "n":tp+fp+fn+tn,
            "precision":ratio(tp,tp+fp), "recall":ratio(tp,tp+fn),
            "false_accept_rate":ratio(fp,fp+tn),
            "false_reject_rate":ratio(fn,tp+fn),
            "false_discovery_rate":ratio(fp,tp+fp)}

def evaluate_verifier_audit(protocol, evidence):
    config = protocol.get("verifier_audit")
    submitted = evidence.get("verifier_audit")
    if not isinstance(config, dict) or not isinstance(submitted, dict):
        return _invalid("Missing verifier-audit config or observations")
    for k in ("evaluator_revision","reference_revision"):
        if not _text(config.get(k)) or submitted.get(k) != config[k]:
            return _invalid("Missing or mismatched pinned "+k)
    eval_id, ref_id = submitted.get("evaluator_id"), submitted.get("reference_id")
    if (not _text(eval_id) or not _text(ref_id) or eval_id.strip()==ref_id.strip()
            or eval_id != evidence.get("independent_evaluator")):
        return _invalid("Evaluator identity mismatch or reference not separately identified")
    # Optional stronger identity binding, if specified in the frozen protocol.
    for key in ("evaluator_id","reference_id"):
        if key in config and (not _text(config[key]) or submitted[key] != config[key]):
            return _invalid("Mismatched pinned "+key)
    fa, fr = config.get("max_false_accept_rate"), config.get("max_false_reject_rate")
    minimum = config.get("min_cases_per_class_per_stratum")
    if not _rate(fa) or not _rate(fr) or type(minimum) is not int or minimum < 1:
        return _invalid("Invalid audit thresholds or denominator requirements")
    cases, rows = config.get("cases"), submitted.get("observations")
    if not isinstance(cases,list) or not cases or not isinstance(rows,list):
        return _invalid("Missing frozen control set or submitted rows")
    expected, artifact_keys = {}, set()
    for c in cases:
        if (not isinstance(c,dict) or not _text(c.get("id"))
                or not _text(c.get("stratum")) or not _digest(c.get("artifact_sha256"))
                or type(c.get("reference_success")) is not bool):
            return _invalid("Malformed frozen reference case")
        case_id, key = c["id"], (c["stratum"],c["artifact_sha256"])
        if case_id in expected or key in artifact_keys:
            return _invalid("Duplicate frozen case or repeated artifact within stratum")
        expected[case_id] = c
        artifact_keys.add(key)
    actual = {}
    for row in rows:
        if (not isinstance(row,dict) or not _text(row.get("id"))
                or type(row.get("evaluator_success")) is not bool):
            return _invalid("Malformed observed verifier verdict")
        k = row["id"]
        if (k in actual or k not in expected
                or row.get("artifact_sha256") != expected[k]["artifact_sha256"]):
            return _invalid("Duplicate, extra or mismatched observed artifact")
        actual[k] = row
    if set(actual) != set(expected):
        return _invalid("Missing preregistered reference cases")
    counts = defaultdict(lambda:dict(tp=0,fp=0,fn=0,tn=0))
    disagreements=[]
    for k,c in expected.items():
        pred, ref = actual[k]["evaluator_success"], c["reference_success"]
        label = "tp" if pred and ref else "fp" if pred else "fn" if ref else "tn"
        counts[c["stratum"]][label] += 1
        if label in ("fp","fn"):
            disagreements.append({"id":k,"stratum":c["stratum"],"type":label})
    metrics={s:_metrics(n) for s,n in sorted(counts.items())}
    total={k:sum(n[k] for n in counts.values()) for k in ("tp","fp","fn","tn")}
    inadequate=[]; failing=[]
    for s,n in metrics.items():
        if n["tp"]+n["fn"] < minimum or n["fp"]+n["tn"] < minimum:
            inadequate.append(s)
        elif n["false_accept_rate"] > fa or n["false_reject_rate"] > fr:
            failing.append(s)
    status = ("insufficient_evidence" if inadequate else
              "reference_disagreement" if failing else "reference_agreement")
    return {"status":status,"by_stratum":metrics,"aggregate":_metrics(total),
            "disagreements":disagreements,"inadequate_strata":inadequate,
            "failing_strata":failing,"reasons":[*(["Insufficient positive/negative reference controls"] if inadequate else []),
            *(["Per-stratum frozen error threshold exceeded"] if failing else [])],
            "note":"Observed agreement against submitted reference labels and matching hashes only; "
                   "reference accuracy, independent identity, artifact bytes, representativeness and causal generalization not authenticated"}

