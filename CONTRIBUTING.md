# Contributing to Turna AI Center

We welcome reproducible improvements to local model tooling, engineering calculations, performance measurements and documentation.

1. Open a focused issue with environment, expected behavior, actual behavior and a minimal synthetic example. Never include API keys, model prompts with private data, real device identifiers or private logs.
2. Keep changes small, document units, input bounds, assumptions and failure behavior.
3. Run `python3 test_core.py` before submitting a pull request. Add regression tests for changed behavior.
4. Distinguish deterministic correctness, mocked tests, actual inference measurements and physical engineering validation. A model-generated answer is not proof of correctness.
5. Keep network access loopback-only by default. External providers require a separate explicit opt-in policy and test evidence. Do not silently add paid routes or automatic task execution.
6. Contributions are licensed under Apache-2.0; include third-party attribution and license notices where applicable. Do not submit code or assets you are not entitled to distribute.

Human review is required for substantive engineering and security changes. The research project does not certify production, electrical safety or fabrication readiness.
