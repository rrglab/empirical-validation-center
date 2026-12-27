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
