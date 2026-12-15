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

**Limitations:** This is a functional prototype, not an accredited certifier. It does not independently authenticate evaluator identity, prove the source data were untampered before submission, test for benchmark contamination, implement randomized trials, or certify causal superiority. It deliberately does not issue `documented_better` until a paired-comparison methodology is implemented. The included evidence is synthetic and demonstrates the pipeline, not any real supplier's quality.

## Roadmap

Signed evidence receipts, external replication, dataset access control, preregistration timestamps, blinded paired outcome comparisons, audit trail, adversarial challenge process, real-world outcome follow-up, and public searchable evidence registry.

## License

MIT. See LICENSE.
