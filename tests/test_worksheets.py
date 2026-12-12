"""Worksheets: IDs, HTML parity with the TypeScript renderer, and PDF output."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from taleemsquare.math import TOPICS
from taleemsquare.worksheets import (
    WorksheetOptionsError,
    create_worksheet,
    encode_worksheet_id,
    parse_worksheet_id,
    render_worksheet_html,
    render_worksheet_pdf,
    to_win_ansi,
    worksheet_from_id,
)

FX = json.loads((Path(__file__).parent / "fixtures" / "worksheets.json").read_text(encoding="utf-8"))
_RENDER = {
    "paper": "paper", "columns": "columns", "showNameLine": "show_name_line",
    "includeAnswerKey": "include_answer_key", "includeSolutions": "include_solutions",
    "footerText": "footer_text", "footerUrl": "footer_url", "lang": "lang",
}


def _kwargs(render: dict) -> dict:  # type: ignore[type-arg]
    return {_RENDER[k]: v for k, v in render.items()}


@pytest.mark.parametrize("index", range(len(FX["sheets"])))
def test_html_is_identical_to_typescript_renderer(index: int) -> None:
    case = FX["sheets"][index]
    o = case["options"]
    ws = create_worksheet(o["topics"], o["count"], o.get("seed"), o.get("difficulty", 2), o.get("title"), o.get("subtitle"))
    assert (ws.id, ws.title, ws.subtitle) == (case["id"], case["title"], case["subtitle"])
    html = render_worksheet_html(ws, **_kwargs(case["render"]))
    assert html == case["html"]


def test_ids_parse_like_typescript() -> None:
    for text, expected in FX["ids"]:
        got = parse_worksheet_id(text)
        if expected is None:
            assert got is None, text
        else:
            assert got == expected, text


def test_win_ansi_matches() -> None:
    for text, expected in FX["toWinAnsi"]:
        assert to_win_ansi(text) == expected, text


def test_worksheet_id_round_trip_reprints_the_same_sheet() -> None:
    ws = create_worksheet(["add-unlike-fractions", "percent-of-number"], 14, seed="my class", difficulty="mixed")
    again = worksheet_from_id(ws.id)
    assert [q.id for q in again.questions] == [q.id for q in ws.questions]
    assert again.id == ws.id
    assert worksheet_from_id(ws.id, title="Custom").title == "Custom"
    assert parse_worksheet_id(encode_worksheet_id(["slope"], 3, 5, 4294967295)) == {
        "topics": ["slope"], "difficulty": 3, "count": 5, "seed": 4294967295,
    }


def test_random_seed_when_none_and_stable_when_given() -> None:
    a = create_worksheet(["slope"], 5)
    b = create_worksheet(["slope"], 5)
    assert a.id != b.id  # 32-bit random seeds (a one in four billion clash is not a concern)
    assert create_worksheet(["slope"], 5, seed=3).id == create_worksheet(["slope"], 5, seed=3).id


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(topics=[], count=5),
        dict(topics=["slope"], count=0),
        dict(topics=["slope"], count=61),
        dict(topics=[t.id for t in TOPICS[:13]], count=20),
        dict(topics=["slope"], count=5, difficulty=4),
    ],
)
def test_invalid_options_raise(kwargs: dict) -> None:  # type: ignore[type-arg]
    with pytest.raises(WorksheetOptionsError):
        create_worksheet(**kwargs)
    with pytest.raises(WorksheetOptionsError):
        worksheet_from_id("nonsense")


def test_html_is_self_contained_and_escaped() -> None:
    ws = create_worksheet(["compare-numbers"], 6, seed=1, title="<script>alert(1)</script>")
    html = ws.to_html(footer_text="a & b", footer_url="javascript:alert(1)")
    assert "<script" not in html and "http" not in html.split("</style>")[1].replace("https://", "x")
    assert "&lt;script&gt;" in html and "a &amp; b" in html
    assert "javascript:" not in html
    assert "<link" not in html and "src=" not in html


def test_answer_key_and_solutions_toggle() -> None:
    ws = create_worksheet(["add-unlike-fractions"], 4, seed=2)
    assert "answer key" in ws.to_html()
    assert "answer key" not in ws.to_html(include_answer_key=False)
    assert "worked solutions" not in ws.to_html()
    assert "worked solutions" in ws.to_html(include_solutions=True)
    assert "size: A4" in ws.to_html(paper="a4") and "size: letter" in ws.to_html()
    with pytest.raises(ValueError):
        ws.to_html(paper="legal")


@pytest.mark.parametrize("paper", ["letter", "a4"])
def test_pdf_every_topic_renders(paper: str) -> None:
    pytest.importorskip("fpdf")
    for chunk in range(0, len(TOPICS), 8):
        ids = [t.id for t in TOPICS[chunk : chunk + 8]]
        ws = create_worksheet(ids, 24, seed=chunk, difficulty="mixed")
        data = render_worksheet_pdf(ws, paper=paper, include_solutions=True, footer_text="Test", footer_url="https://example.com")
        assert data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")
        assert len(data) > 3000
        pages = len(re.findall(rb"/Type\s*/Page\b", data))
        assert pages >= 3


def test_pdf_options_and_methods(tmp_path: Path) -> None:
    pytest.importorskip("fpdf")
    ws = create_worksheet(["add-unlike-fractions"], 10, seed=9)
    path = ws.save_pdf(tmp_path / "out.pdf", columns=1, show_name_line=False, include_answer_key=False)
    assert path.read_bytes().startswith(b"%PDF-")
    html_path = ws.save_html(tmp_path / "out.html")
    assert html_path.read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
    with pytest.raises(ValueError):
        ws.to_pdf(paper="legal")
    with pytest.raises(ValueError):
        ws.to_pdf(columns=3)
