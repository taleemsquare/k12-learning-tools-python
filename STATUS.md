# STATUS: taleemsquare 0.1.0 (Python edition), ready to publish, NOT published

Nothing has been pushed, uploaded or registered. taleemsquare.com was not touched.

## What is ready
- Library: `taleemsquare.math` (31 calculators, 73 topics, answer checker), `.worksheets` (HTML, optional PDF via fpdf2), `.curriculum` (82 topics, 5 systems, plan with CSV/.ics), `.english` (12 CC BY 4.0 passages, US/UK spelling). Zero required dependencies, Python 3.9+, typed (`py.typed`).
- CLI `taleemsquare`: worksheet, solve, topics, plan, question, check, passage.
- Packaging: `pyproject.toml` (hatchling, `MIT AND CC-BY-4.0`, LICENSE + LICENSE-CONTENT, classifiers, keywords, URLs with the UTM homepage), README, CHANGELOG, CONTRIBUTING, SECURITY, issue templates, `.github/workflows/ci.yml` (3.9 to 3.13, ruff, build, twine) and `release.yml` (Trusted Publishing, environment `pypi`, `id-token: write`, no tokens).
- Built `dist/taleemsquare-0.1.0.tar.gz` and `.whl`; `twine check` PASSED for both; wheel contains the JSON data, py.typed and both licences. Installed the wheel with `[pdf]` in a fresh Python 3.12 venv; CLI (`--version`, `solve fraction 3/4 + 1/6`, `topics --grade 5 --country UK`, PDF worksheet) works.
- Name check: `pip index versions taleemsquare` found nothing, so the name was free at build time. Re-check just before publishing.
- Only tutoring link: README "Built by TaleemSquare", `/free-math-assessment` (a verified path) with `utm_source=pypi&utm_medium=referral&utm_campaign=opensource_education&utm_content=readme`. No prices, ratings or counts stated.

## Test numbers (Python 3.9.25, also run under 3.12)
- 885 passed, 1 skipped (a TS-only large-n combinations comparison, covered by exact tests). Runtime about 25 s. `ruff check .` clean.
- Accuracy: 73 topics x 3 levels x 420 seeds independently re-verified (separate exact Fraction evaluator, equations by substitution), plus mutation tests that prove the verifiers catch wrong answers.
- Parity with the TS engine: 89,352 question hashes (73 x 3 x 408), full-object fixtures, 388 calculator cases, 47,527 answer checks, curriculum, English, 6 worksheet HTML files byte-identical.

## Deliberate differences and findings
- Place-value questions name the place when the digit repeats ("digit 9 in 3,997" is ambiguous in the TS version). Worth fixing in the TS repo too.
- combinations/permutations are exact in Python; the TS version uses floats and loses precision for large n.
- TS `parseRational` throws RangeError above 2^53 although its docs say it returns null.
- Non-US grade placements are age-equivalent estimates (stated in README and CLI).

## Publishing steps (owner)
1. Create the GitHub repo `taleemsquare/k12-learning-tools-python` (public, empty). From `/home/claude/w/python-lib`: `git init && git add . && git commit -m "taleemsquare 0.1.0" && git branch -M main && git remote add origin git@github.com:taleemsquare/k12-learning-tools-python.git && git push -u origin main`. Check CI goes green.
2. In the GitHub repo: Settings > Environments > New environment named `pypi` (optionally require your approval).
3. On pypi.org (log in, enable 2FA): Account > Publishing > "Add a new pending publisher". Fill in: PyPI project name `taleemsquare`, owner `taleemsquare`, repository `k12-learning-tools-python`, workflow `release.yml`, environment `pypi`.
4. Optional dry run on test.pypi.org first with the same pending-publisher form (would need a copy of the workflow pointed at TestPyPI).
5. On GitHub: Releases > Draft a new release, tag `v0.1.0` (matches `__version__`), Publish. The Release workflow runs tests, builds, `twine check`, then publishes through OIDC.
6. Verify: `pip install taleemsquare` in a clean venv, open https://pypi.org/project/taleemsquare/ and check the README renders and the links work.
7. Later releases: bump `__version__` in `src/taleemsquare/__init__.py`, update CHANGELOG, tag and release again.

Note: tests/fixtures are made by `node tools/make_fixtures.mjs <path to k12-learning-tools>` and data by `node tools/export_data.mjs`; rerun both if the TS repo changes.
