# Empirical Validation Center (EVC) — executable prototype

Open, evidence-first outcome validation for humans, AI, services and organizations.

## Run

```bash
python -m unittest discover -s tests -v
python -m evc examples/protocol.json examples/evidence.json --out result.json
```

No third-party dependencies. Python 3.11+.

## Evidence contract

A protocol is fixed before observations and identified by SHA-256. An evidence submission includes the matching protocol hash, sample-level results, evaluator identification, data provenance and conflict disclosure. Output includes evidence hash, sample count, Wilson 95% lower confidence bound, failure count, scope and decision.

The `documented_good` decision requires all metadata, enough samples, no excess critical failures, and a Wilson lower bound at or above the prespecified success threshold. `documented_insufficient` means observed performance or critical failures violate the protocol. Missing metadata, too few observations, or ambiguous statistical evidence return `insufficient_evidence`.

## Metadata-invariance gate

A protocol may include a `metadata_invariance` section to test whether an evaluator changes its score when only author, institution, rank, reputation or other declared metadata changes:

```json
{
  "metadata_invariance": {
    "pair_key": "case_id",
    "content_hash_field": "content_hash",
    "score_field": "score",
    "baseline_variant": "masked",
    "altered_variant": "attributed",
    "max_abs_delta": 0.0
  }
}
```

Evidence then supplies paired `metadata_observations`. Each pair must contain one baseline and one altered variant, the same content hash, and finite numeric scores. Observation IDs must be unique, with distinct variant labels. Optional preregistered `min_pairs` (default 1) and `required_pair_keys` constrain coverage. The evaluator returns `metadata_invariant` only when all paired scores remain within tolerance. A score change is `metadata_drift`; missing or malformed pairs return `insufficient_evidence`. When configured, either result blocks `documented_good` without erasing an already documented negative outcome. Matching submitted hashes are checked for equality, not independently recomputed from raw content; no claim of causal metadata influence is made without independently controlled input construction.

This is a measurement gate, not a quality score. It does not infer why a model changed its score and does not authorize or reject any real-world action. It operationalizes the rule: identical evidence plus changed authority metadata must not produce a different evidential score.

**Limitations:** This is a functional prototype, not an accredited certifier. It does not independently authenticate evaluator identity, prove the source data were untampered before submission, test for benchmark contamination, implement randomized trials, or certify causal superiority. It deliberately does not issue `documented_better` until a paired-comparison methodology is implemented. The included evidence is synthetic and demonstrates the pipeline, not any real supplier's quality.

## Roadmap

Signed evidence receipts, external replication, dataset access control, preregistration timestamps, audit trail, adversarial challenge process, real-world outcome follow-up, and public searchable evidence registry.

## License

MIT. See LICENSE.

## Verifier reference-control audit (optional)

The Goodhart Mirage ([paper](https://arxiv.org/abs/2612.39507)) motivates auditing the grader itself, not equating its score with correct work. An optional `verifier_audit` config freezes reference cases by ID, stratum, SHA-256 and reference_success (boolean), pinned evaluator/reference revisions, optional identity bindings, explicit false-accept/reject thresholds and minimum positive/negative cases per stratum. The evidence supplies `verifier_audit` with evaluator_id (matching independent_evaluator), a distinct reference_id, the two revision strings, and observations containing id, artifact_sha256, evaluator_success (boolean). All frozen cases must match exactly; repeated artifacts within a stratum cannot inflate the control counts.

The audit reports TP/FP/FN/TN, precision, recall, false-accept rate FP/(FP+TN), false-reject rate FN/(TP+FN), and false-discovery rate FP/(TP+FP), by stratum and aggregate. Undefined ratios are null. Every stratum must meet the frozen requirements individually; aggregate averages cannot hide model-specific failures. Missing/invalid controls or excessive disagreement block a positive EVC claim, preserving an already recorded negative result as observed. No gate is introduced when the protocol did not opt in.

This is a bounded reference-agreement instrument, not an authenticated oracle. Matching submitted digests, revision strings, and distinct names do not prove actual source bytes, independent custody, or reference correctness. Use blinded human/domain controls, both agreement and disagreement spot audits, held-out tasks and a frozen comparison of selected candidates before interpreting optimization lift. The included tests are synthetic and do not reproduce the paper's benchmark.
