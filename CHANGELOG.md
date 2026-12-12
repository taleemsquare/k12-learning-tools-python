# Changelog

## 0.1.0 (first release)

- `taleemsquare.math`: 31 exact step-by-step calculators (`fractions.Fraction`), a question generator and answer checker for 73 topics, deterministic with a seed.
- `taleemsquare.worksheets`: self-contained HTML (Letter or A4) with answer key, worked solutions and a sheet ID that reprints the same sheet; PDF through the optional `pdf` extra (fpdf2).
- `taleemsquare.curriculum`: 82-topic map with prerequisites and US, England, Canada, Australia and IB grade equivalents; homeschool plan generator with CSV and .ics export.
- `taleemsquare.english`: 12 original passages with questions (CC BY 4.0) and US/UK spelling helpers.
- Command line: `taleemsquare worksheet | solve | topics | plan | question | check | passage`.
- Ported from the TypeScript K-12 Learning Tools with exact parity on 89,352 generated questions and 47,527 answer checks.

Differences from the TypeScript version:

- `combinations` and `permutations` use exact Python integers (the TypeScript version uses floats and loses precision for large inputs).
- Place-value questions name the place ("the digit 9 in the hundreds place") when the digit repeats in the number, which removes an ambiguous question.
