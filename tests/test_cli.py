from __future__ import annotations

import json

import pytest

from taleemsquare.cli import _SOLVERS, main

EXAMPLES = {
    "system": "1 1 5 1 -1 1",
    "line": "0 0 2 4",
    "trig": "sin 30",
    "unit-rate": "150 3 hour",
}


def run(capsys, *argv):
    rc = main(list(argv))
    out = capsys.readouterr()
    return rc, out.out, out.err


def test_solve_fraction_example(capsys):
    rc, out, _ = run(capsys, "solve", "fraction", "3/4", "+", "1/6")
    assert rc == 0
    assert out.splitlines()[0] == "11/12"


def test_solve_fraction_single_argument(capsys):
    rc, out, _ = run(capsys, "solve", "fraction", "3/4 + 1/6")
    assert rc == 0 and out.startswith("11/12")


def test_every_solver_example_runs(capsys):
    assert len(_SOLVERS) == 31
    for name, (example, _fn) in _SOLVERS.items():
        text = EXAMPLES.get(name, example.replace(" [deg|rad]", ""))
        rc, out, err = run(capsys, "solve", name, *text.split())
        assert rc == 0, (name, err)
        assert out.strip()


def test_solve_json(capsys):
    rc, out, _ = run(capsys, "solve", "--json", "simplify", "18/24")
    assert rc == 0
    assert json.loads(out)["result"] == "3/4"


def test_solve_bad_input_is_friendly(capsys):
    rc, out, err = run(capsys, "solve", "fraction", "3/4", "+", "abc")
    assert rc == 2 and "Traceback" not in err and err.startswith("taleemsquare:")
    rc, _, err = run(capsys, "solve", "nope")
    assert rc == 2 and "Unknown calculator" in err


def test_topics_grade_country(capsys):
    rc, out, _ = run(capsys, "topics", "--grade", "5", "--country", "UK")
    assert rc == 0
    assert out.startswith("England") and "Year 5" in out
    rc, out, _ = run(capsys, "topics", "--practice")
    assert "73 practice topics" in out


def test_topics_bad_grade(capsys):
    rc, _, err = run(capsys, "topics", "--grade", "99")
    assert rc == 2 and "Unknown grade" in err


def test_worksheet_text_html_and_reprint(capsys, tmp_path):
    rc, out, _ = run(capsys, "worksheet", "--topic", "add-unlike-fractions", "--count", "5", "--seed", "3")
    assert rc == 0
    sheet_id = next(line for line in out.splitlines() if line.startswith("Worksheet ID:")).split(": ")[1]
    f1, f2 = tmp_path / "a.html", tmp_path / "b.html"
    assert run(capsys, "worksheet", "--topic", "add-unlike-fractions", "--count", "5", "--seed", "3", "--html", str(f1))[0] == 0
    assert run(capsys, "worksheet", "--from-id", sheet_id, "--html", str(f2))[0] == 0
    assert f1.read_text(encoding="utf-8") == f2.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in f1.read_text(encoding="utf-8")


def test_worksheet_pdf(capsys, tmp_path):
    pytest.importorskip("fpdf")
    out = tmp_path / "o.pdf"
    rc, _, _ = run(capsys, "worksheet", "--topic", "add-unlike-fractions", "--count", "20", "--level", "mixed", "--pdf", str(out))
    assert rc == 0 and out.read_bytes().startswith(b"%PDF")


def test_worksheet_errors(capsys):
    assert run(capsys, "worksheet")[0] == 2
    assert run(capsys, "worksheet", "--topic", "not-a-topic")[0] == 2
    assert run(capsys, "worksheet", "--topic", "slope", "--level", "9")[0] == 2


def test_question_and_check(capsys):
    rc, out, _ = run(capsys, "question", "--topic", "slope", "--seed", "1", "--show-answer")
    assert rc == 0 and "Answer:" in out
    answer = out.split("Answer: ")[1].splitlines()[0]
    assert run(capsys, "check", "slope:2:1", answer)[0] == 0
    assert run(capsys, "check", "slope:2:1", "999")[0] == 1


def test_plan_exports(capsys, tmp_path):
    csv, ics = tmp_path / "p.csv", tmp_path / "p.ics"
    rc, _, _ = run(capsys, "plan", "--grade", "5", "--country", "UK", "--weeks", "3", "--start", "2027-01-04",
                   "--csv", str(csv), "--ics", str(ics))
    assert rc == 0
    assert csv.read_text(encoding="utf-8").strip()
    assert "BEGIN:VCALENDAR" in ics.read_text(encoding="utf-8")


def test_passage_and_help(capsys):
    rc, out, _ = run(capsys, "passage")
    assert rc == 0 and len(out.strip().splitlines()) == 12
    rc, out, _ = run(capsys)  # no command: prints help
    assert "COMMAND" in out or "usage" in out
