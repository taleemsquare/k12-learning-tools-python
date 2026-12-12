# taleemsquare

Free K-12 math and English learning tools for Python. Exact step-by-step calculators, worksheet and question generators with answer checking, a curriculum map with US, England, Canada, Australia and IB grade equivalents, and a homeschool plan builder.

- **Zero dependencies.** Pure Python 3.9 or newer. PDF output is an optional extra.
- **Exact maths.** Fractions are real `fractions.Fraction` values, so `3/4 + 1/6` is `11/12`, never `0.9166...`.
- **Reproducible.** The same seed always gives the same questions, on every machine.
- **Private.** It makes no network calls and collects nothing. It never reads or writes a file unless you ask it to save one.
- **Open.** Code is MIT. Educational content is CC BY 4.0.

This is the Python edition of the open source [K-12 Learning Tools](https://github.com/taleemsquare/k12-learning-tools). It matches the TypeScript engine question for question (see [Accuracy](#accuracy)).

## Install

```bash
pip install taleemsquare            # everything except PDF files
pip install "taleemsquare[pdf]"     # adds PDF worksheets (installs fpdf2)
```

## Quick start

### Step-by-step calculators

```python
from taleemsquare.math import fraction_calculator, solve_quadratic

r = fraction_calculator("3/4", "+", "1/6")
print(r.result)      # 11/12
print(r.explain())   # numbered steps, ready to show a student

q = solve_quadratic(1, -3, 2)
print(q.value)       # the exact roots
```

There are 31 calculators: fractions, mixed numbers, decimals, linear equations and systems, quadratics, lines, area, perimeter, volume, Pythagorean theorem, trigonometry, statistics, percentages, ratios, proportions, unit conversion, probability, combinations and permutations. Every one returns the result, a machine-readable value and the steps.

From the command line:

```bash
taleemsquare solve fraction 3/4 + 1/6
taleemsquare solve list
```

### Questions that check themselves

```python
from taleemsquare.math import generate_question, check_answer

q = generate_question("add-unlike-fractions", seed=42, difficulty=2)
print(q.prompt)
print(q.answer, q.solution)          # answer and worked steps
print(check_answer(q, "11/12").correct)
print(q.id)                          # "add-unlike-fractions:2:42" rebuilds the same question
```

73 topics from kindergarten to pre-calculus. `check_answer` accepts equivalent forms (`0.5`, `1/2`, `2/4`) and gives feedback on wrong answers.

### Worksheets

```python
from taleemsquare.worksheets import create_worksheet

ws = create_worksheet(["add-unlike-fractions", "equivalent-fractions"], count=20, seed="class-5b", difficulty=2)
ws.save_html("fractions.html", paper="a4", include_solutions=True)
ws.save_pdf("fractions.pdf")          # needs taleemsquare[pdf]
print(ws.id)                          # reprint the identical sheet later
```

```bash
taleemsquare worksheet --topic add-unlike-fractions --count 20 --level mixed --pdf out.pdf
taleemsquare worksheet --from-id add-unlike-fractions.equivalent-fractions_m20_ohfiu9 --html again.html
```

The HTML is one self-contained file (no scripts, no external requests) with an answer key and optional worked solutions. Use `--paper a4` or `--paper letter`.

### Curriculum map and homeschool plans

```python
from taleemsquare.curriculum import topics_for_grade_level, create_learning_plan

topics = topics_for_grade_level("england", "Y5", "math")
plan = create_learning_plan("uk", "5", ["math"], weeks=12, days_per_week=4,
                            minutes_per_session=30, start_date="2027-01-04")
open("plan.csv", "w", newline="").write(plan.to_csv())
open("plan.ics", "w", newline="").write(plan.to_ics())   # import into any calendar app
```

```bash
taleemsquare topics --grade 5 --country UK
taleemsquare plan --grade 5 --country UK --weeks 12 --start 2027-01-04 --csv plan.csv --ics plan.ics
```

82 topics with prerequisites, US Common Core codes and approximate placements in each system. Non-US placements are age-equivalent estimates, not quotations of those curricula.

### English

```python
from taleemsquare.english import PASSAGES, localize_spelling, passage_questions

print(len(PASSAGES))                          # 12 original passages with questions
print(localize_spelling("color", "en-GB"))    # colour
```

## Accuracy

A maths library is only useful if it is right, so the test suite is built to catch mistakes:

- **Independent re-checking.** For every one of the 73 topics, the suite generates 420 seeds at each of the 3 difficulty levels and re-verifies every answer with a separate exact-fraction evaluator that shares no code with the library (equations are checked by substitution). That is over 90,000 questions per run.
- **Mutation tests.** Each verifier is shown deliberately wrong answers to prove it would catch them.
- **Parity with the TypeScript engine.** Fixtures made by the original engine (89,352 questions across all topics, levels and seeds, 47,527 answer checks, all calculator cases, the curriculum data, English passages and worksheet HTML) must match exactly.
- Python 3.9 to 3.13 are tested in CI.

Known differences from the TypeScript version: `combinations` and `permutations` are exact for any size (Python integers), and place-value questions name the place when a digit repeats in the number, so the question is never ambiguous.

Found a wrong answer? Please [open an issue](https://github.com/taleemsquare/k12-learning-tools-python/issues) with the question ID.

## Privacy

No network calls, no telemetry, no analytics, no accounts. Everything runs on your computer. Nothing about learners is stored or sent anywhere. Worksheets are generated from a seed, not from personal data, so it is safe to use in a classroom or with children.

## Licence

Code: MIT (`LICENSE`). Educational content (passages, word lists, curriculum map, question and solution wording): CC BY 4.0 (`LICENSE-CONTENT`). If you reuse the content, please credit "Content from TaleemSquare K-12 Learning Tools, CC BY 4.0". Official curriculum documents are not included or relicensed.

## Built by TaleemSquare

TaleemSquare teaches maths and English online, one to one, with a real teacher, for K-12 students. If you are a parent who would like a person to help your child, you can [book a free 45-minute assessment](https://taleemsquare.com/free-math-assessment?utm_source=pypi&utm_medium=referral&utm_campaign=opensource_education&utm_content=readme). No payment or card details are needed to book.
