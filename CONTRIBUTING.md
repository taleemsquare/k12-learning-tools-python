# Contributing

Thank you for helping. Wrong answers and unclear questions are the most valuable reports: open an issue with the question ID (for example `add-unlike-fractions:2:42`).

## Set up

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

## Ground rules

- Keep the library dependency-free (fpdf2 stays optional) and Python 3.9 compatible. No network calls, no telemetry.
- Every topic needs an independent verifier in `tests/verifiers.py` that does not reuse library code.
- Questions must stay deterministic for a given seed. Changing a generator changes its output, so say so in the changelog.
- Use plain, clear English in anything a learner reads. No prices or promises in docs.
- Parity fixtures come from the TypeScript engine (`node tools/make_fixtures.mjs <path-to-k12-learning-tools>`). If you intentionally diverge, update the parity test and explain why.
- Code is MIT, content is CC BY 4.0. By contributing you agree to those licences.
