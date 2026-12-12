"""PDF worksheets with fpdf2 (optional extra: ``pip install "taleemsquare[pdf]"``).

Uses the 14 standard PDF fonts, so nothing is downloaded or embedded and the files are small.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, List, Optional, Tuple

from ..math.questions import Question
from .html import default_columns
from .model import Worksheet

if TYPE_CHECKING:  # pragma: no cover
    from fpdf import FPDF

_SIZES = {"letter": (612.0, 792.0), "a4": (595.28, 841.89)}
_NAVY = (19, 42, 70)
_GREY = (100, 116, 140)
_RULE = (148, 163, 184)

_REPLACEMENTS: List[Tuple[str, str]] = [
    ("\u2212", "-"), ("\u2013", "-"), ("\u2014", "-"),
    ("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'),
    ("\u2264", "<="), ("\u2265", ">="), ("\u2260", "!="), ("\u2248", "~"),
    ("\u221a", "sqrt"), ("\u221b", "cbrt"), ("\u03c0", "pi"), ("\u03b8", "theta"),
    ("\u0394", "change in "), ("\u2032", "'"), ("\u2026", "..."), ("\u2153", "1/3"),
    ("\u207b\u00b9", "^-1"), ("\u2070", "^0"), ("\u2074", "^4"), ("\u2075", "^5"),
    ("\u2076", "^6"), ("\u2077", "^7"), ("\u2078", "^8"), ("\u2079", "^9"),
    ("\u207f", "^n"), ("\u207b", "^-"), ("\u2099", "n"), ("\u2081", "1"), ("\u2082", "2"),
    ("\u2713", "(ok)"),
]


def to_win_ansi(text: str) -> str:
    """Maps maths symbols onto the Windows-1252 range the standard PDF fonts can print.

    ``π`` becomes ``pi``, ``√`` becomes ``sqrt``, ``−`` becomes ``-``; anything else that cannot be
    encoded becomes ``?`` so PDF output never fails.
    """
    out = text
    for old, new in _REPLACEMENTS:
        out = out.replace(old, new)
    return re.sub(r"[^\x20-\x7e\xa0-\xff\n]", "?", out)


def _import_fpdf() -> Any:
    try:
        from fpdf import FPDF
    except ImportError as exc:  # pragma: no cover - exercised only without the extra
        raise ImportError(
            'PDF output needs fpdf2. Install it with: pip install "taleemsquare[pdf]"'
        ) from exc
    return FPDF


class _Ctx:
    def __init__(self, pdf: FPDF, size: Tuple[float, float], footer: str, ws: Worksheet) -> None:
        self.pdf = pdf
        self.size = size
        self.margin = 42.0
        self.y = 0.0  # distance from the TOP of the page, in points
        self.footer = footer
        self.ws = ws
        self.pages = 0

    def width(self, text: str, bold: bool, size: float) -> float:
        self.pdf.set_font("Helvetica", "B" if bold else "", size)
        return float(self.pdf.get_string_width(text))

    def wrap(self, text: str, bold: bool, size: float, width: float) -> List[str]:
        words = re.split(r"\s+", to_win_ansi(text))
        lines: List[str] = []
        line = ""
        for word in words:
            nxt = f"{line} {word}" if line else word
            if self.width(nxt, bold, size) <= width or not line:
                line = nxt
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
        return lines

    def text(self, x: float, y: float, txt: str, bold: bool, size: float, grey: bool = False) -> None:
        self.pdf.set_font("Helvetica", "B" if bold else "", size)
        self.pdf.set_text_color(*(_GREY if grey else _NAVY))
        self.pdf.text(x, y, to_win_ansi(txt))

    def line(self, x1: float, y1: float, x2: float, y2: float, thickness: float, color: Tuple[int, int, int]) -> None:
        self.pdf.set_draw_color(*color)
        self.pdf.set_line_width(thickness)
        self.pdf.line(x1, y1, x2, y2)

    def new_page(self, title: str) -> None:
        self.pdf.add_page()
        self.pages += 1
        w, _ = self.size
        y = self.margin
        title_width = w - self.margin * 2 - 200
        size = 17.0
        while size > 13 and self.width(to_win_ansi(title), True, size) > title_width:
            size -= 0.5
        lines = self.wrap(title, True, size, title_width)[:2]
        for i, line in enumerate(lines):
            self.text(self.margin, y + 16 + i * (size + 3), line, True, size)
        extra = (len(lines) - 1) * (size + 3)
        self.text(self.margin, y + 32 + extra, self.ws.subtitle, False, 9.5, grey=True)
        wid = to_win_ansi(self.ws.id)
        id_size = max(5.0, min(8.0, (8 * 190) / max(self.width(wid, True, 8), 1)))
        id_width = self.width(wid, True, id_size)
        label_width = self.width("Worksheet ID", False, 8)
        self.text(w - self.margin - label_width, y + 14, "Worksheet ID", False, 8, grey=True)
        self.text(w - self.margin - id_width, y + 26, wid, True, id_size)
        y += 40 + extra
        self.line(self.margin, y, w - self.margin, y, 1.5, _NAVY)
        self.y = y + 18

    def ensure_space(self, needed: float, title: str) -> None:
        if self.y + needed > self.size[1] - self.margin - 24:
            self.new_page(title)

    def draw_footers(self) -> None:
        w, h = self.size
        for i in range(self.pages):
            self.pdf.page = i + 1
            label = f"{self.footer + '   ' if self.footer else ''}Page {i + 1} of {self.pages}"
            text = to_win_ansi(label)
            width = self.width(text, False, 8)
            self.text((w - width) / 2, h - self.margin + 14, text, False, 8, grey=True)


def _question_height(q: Question, ctx: _Ctx, col_width: float) -> float:
    lines = len(ctx.wrap(q.prompt, False, 11, col_width - 22))
    return lines * 14 + (20 if q.kind == "choice" else 26) + 10


def render_worksheet_pdf(
    ws: Worksheet,
    paper: str = "letter",
    columns: Optional[int] = None,
    show_name_line: bool = True,
    include_answer_key: bool = True,
    include_solutions: bool = False,
    footer_text: Optional[str] = None,
    footer_url: Optional[str] = None,
    lang: str = "en",
) -> bytes:
    """Renders the worksheet (and optionally the answer key and worked solutions) to PDF bytes."""
    FPDF = _import_fpdf()
    if paper not in _SIZES:
        raise ValueError('paper must be "letter" or "a4"')
    size = _SIZES[paper]
    pdf = FPDF(unit="pt", format=size)
    pdf.set_auto_page_break(False)
    pdf.set_margins(0, 0, 0)
    pdf.set_title(to_win_ansi(f"{ws.title} ({ws.id})"))
    pdf.set_subject("Math worksheet")
    pdf.set_creator("taleemsquare (Python)")
    pdf.set_producer("taleemsquare (Python)")
    footer_url_text = re.sub(r"^https://", "", footer_url) if footer_url else None
    footer = " \u00b7 ".join(p for p in (footer_text, footer_url_text) if p)
    ctx = _Ctx(pdf, size, footer, ws)
    w = size[0]
    usable = w - ctx.margin * 2
    cols = columns or default_columns(ws.questions)
    if cols not in (1, 2):
        raise ValueError("columns must be 1 or 2")
    gap = 24.0
    col_width = (usable - gap) / 2 if cols == 2 else usable

    ctx.new_page(ws.title)
    if show_name_line is not False:
        half = (usable - 20) / 2
        ctx.text(ctx.margin, ctx.y, "Name:", False, 10.5)
        ctx.line(ctx.margin + 36, ctx.y + 2, ctx.margin + half, ctx.y + 2, 0.6, _RULE)
        ctx.text(ctx.margin + half + 20, ctx.y, "Date:", False, 10.5)
        ctx.line(ctx.margin + half + 52, ctx.y + 2, w - ctx.margin, ctx.y + 2, 0.6, _RULE)
        ctx.y += 28

    # Lay questions out row by row so two-column rows stay aligned.
    for i in range(0, len(ws.questions), cols):
        row = ws.questions[i : i + cols]
        row_height = max(_question_height(q, ctx, col_width) for q in row)
        ctx.ensure_space(row_height, ws.title)
        for c, q in enumerate(row):
            x = ctx.margin + c * (col_width + gap)
            y = ctx.y
            ctx.text(x, y, f"{i + c + 1}.", True, 11)
            for line in ctx.wrap(q.prompt, False, 11, col_width - 22):
                ctx.text(x + 22, y, line, False, 11)
                y += 14
            if q.kind == "choice" and q.choices:
                text = "     ".join(f"({chr(65 + k)}) {ch}" for k, ch in enumerate(q.choices))
                lines = ctx.wrap(text, False, 10.5, col_width - 22)
                for j, line in enumerate(lines):
                    ctx.text(x + 22, y + 4 + j * 13, line, False, 10.5)
            else:
                ctx.line(x + 22, y + 12, x + min(col_width, 260.0), y + 12, 0.6, _RULE)
        ctx.y += row_height

    if include_answer_key is not False:
        title = f"{ws.title}: answer key"
        ctx.new_page(title)
        key_cols = 3
        key_width = (usable - gap * (key_cols - 1)) / key_cols
        per_col = -(-len(ws.questions) // key_cols)
        top = ctx.y
        lowest = top
        for i, q in enumerate(ws.questions):
            col = i // per_col
            row_index = i % per_col
            x = ctx.margin + col * (key_width + gap)
            y = top + row_index * 18
            lines = ctx.wrap(f"{i + 1}.  {q.answer}", False, 10.5, key_width)
            ctx.text(x, y, lines[0] if lines else "", False, 10.5)
            lowest = max(lowest, y)
        ctx.y = lowest + 24

    if include_solutions:
        title = f"{ws.title}: worked solutions"
        ctx.new_page(title)
        for i, q in enumerate(ws.questions):
            items: List[Tuple[str, bool, float, float]] = []
            for t in ctx.wrap(f"{i + 1}. {q.prompt}", True, 10.5, usable):
                items.append((t, True, 10.5, 0.0))
            for s in q.solution:
                for t in ctx.wrap(s.text, False, 10, usable - 14):
                    items.append((t, False, 10.0, 14.0))
                if s.math:
                    for part in s.math.split("\n"):
                        for t in ctx.wrap(part, False, 10, usable - 28):
                            items.append((t, False, 10.0, 28.0))
            for t in ctx.wrap(f"Answer: {q.answer}", True, 10, usable - 14):
                items.append((t, True, 10.0, 14.0))
            ctx.ensure_space(len(items) * 13 + 10, title)
            for text, bold, fsize, indent in items:
                ctx.text(ctx.margin + indent, ctx.y, text, bold, fsize)
                ctx.y += 13
            ctx.y += 10

    ctx.draw_footers()
    return bytes(pdf.output())
