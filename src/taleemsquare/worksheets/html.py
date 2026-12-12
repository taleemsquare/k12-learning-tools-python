"""Self-contained printable HTML worksheets (no scripts, no external requests)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Sequence
from urllib.parse import urlsplit

from ..math.questions import Question
from .model import Worksheet

_ESC: Dict[str, str] = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}


def escape_html(text: str) -> str:
    return "".join(_ESC.get(c, c) for c in text)


@dataclass
class RenderOptions:
    """Options shared by the HTML and PDF renderers."""

    #: ``letter`` or ``a4``.
    paper: str = "letter"
    #: 1 or 2 question columns. Default 2 for short questions, 1 otherwise.
    columns: Optional[int] = None
    show_name_line: bool = True
    include_answer_key: bool = True
    include_solutions: bool = False
    #: Small text at the bottom of each page, e.g. your school or website. Plain text only.
    footer_text: Optional[str] = None
    #: Optional link printed under the footer text (https only).
    footer_url: Optional[str] = None
    #: Page language for screen readers.
    lang: str = "en"


def _safe_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        return None
    if parts.scheme != "https" or not host:
        return None
    netloc = host + (f":{parts.port}" if parts.port else "")
    return f"https://{netloc}{parts.path or '/'}" + (f"?{parts.query}" if parts.query else "") + (
        f"#{parts.fragment}" if parts.fragment else ""
    )


def default_columns(questions: Sequence[Question]) -> int:
    longest = max(len(q.prompt) for q in questions)
    return 2 if longest <= 48 else 1


def _choice_line(q: Question) -> str:
    if q.kind != "choice" or not q.choices:
        return ""
    inner = "".join(
        f'<span class="choice"><span class="letter">{chr(65 + i)}</span> {escape_html(c)}</span>'
        for i, c in enumerate(q.choices)
    )
    return f'<div class="choices">{inner}</div>'


def _css(paper: str) -> str:
    size = "A4" if paper == "a4" else "letter"
    return f"""
  @page {{ size: {size}; margin: 14mm 14mm 16mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Helvetica Neue", Arial, sans-serif; color: #132a46; margin: 0; font-size: 12pt; line-height: 1.45; }}
  .sheet {{ max-width: 190mm; margin: 0 auto; padding: 8mm 0; }}
  header {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #132a46; padding-bottom: 6px; margin-bottom: 14px; gap: 12px; }}
  h1 {{ font-size: 18pt; margin: 0; }}
  h2 {{ font-size: 14pt; margin: 0 0 10px; }}
  .sub {{ color: #475569; font-size: 10pt; margin: 2px 0 0; }}
  .meta {{ text-align: right; font-size: 9pt; color: #475569; }}
  .name {{ display: flex; gap: 18px; font-size: 11pt; margin: 0 0 16px; }}
  .name span {{ flex: 1; border-bottom: 1px solid #94a3b8; padding-bottom: 2px; }}
  ol.questions {{ margin: 0; padding: 0; list-style: none; counter-reset: q; display: grid; gap: 14px 28px; }}
  ol.questions.cols-2 {{ grid-template-columns: 1fr 1fr; }}
  ol.questions > li {{ counter-increment: q; break-inside: avoid; display: grid; grid-template-columns: 2.2em 1fr; }}
  ol.questions > li::before {{ content: counter(q) "."; font-weight: 700; }}
  .answer-line {{ display: block; border-bottom: 1px solid #94a3b8; height: 1.6em; margin-top: 4px; width: 75%; }}
  .choices {{ display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 4px; }}
  .letter {{ display: inline-block; min-width: 1.4em; height: 1.4em; border: 1px solid #94a3b8; border-radius: 50%; text-align: center; font-size: 9pt; line-height: 1.35em; }}
  .page-break {{ break-before: page; }}
  ol.key {{ columns: 3; column-gap: 24px; padding-left: 1.6em; }}
  ol.key li {{ break-inside: avoid; margin-bottom: 4px; }}
  .solution {{ break-inside: avoid; margin-bottom: 12px; }}
  .solution p {{ margin: 2px 0; }}
  .solution .math {{ font-family: "Courier New", monospace; background: #f8fafc; padding: 1px 6px; border-radius: 3px; display: inline-block; }}
  footer {{ margin-top: 24px; font-size: 8.5pt; color: #64748b; text-align: center; }}
  footer a {{ color: inherit; }}
  @media screen {{ body {{ background: #e2e8f0; }} .sheet {{ background: #fff; padding: 14mm; margin: 16px auto; box-shadow: 0 1px 4px rgba(0,0,0,.15); }} }}
"""


def _check_paper(paper: str) -> None:
    if paper not in ("letter", "a4"):
        raise ValueError('paper must be "letter" or "a4"')


def render_worksheet_html(
    ws: Worksheet,
    paper: str = "letter",
    columns: Optional[int] = None,
    show_name_line: bool = True,
    include_answer_key: bool = True,
    include_solutions: bool = False,
    footer_text: Optional[str] = None,
    footer_url: Optional[str] = None,
    lang: str = "en",
) -> str:
    """Renders a complete, self-contained, printable HTML document."""
    _check_paper(paper)
    cols = columns or default_columns(ws.questions)
    if cols not in (1, 2):
        raise ValueError("columns must be 1 or 2")
    url = _safe_url(footer_url)
    footer = ""
    if footer_text or url:
        link = ""
        if url:
            parts = urlsplit(url)
            shown = (parts.netloc + parts.path.rstrip("/")) if parts.path != "/" else parts.netloc
            link = f' · <a href="{escape_html(url)}">{escape_html(shown)}</a>'
        footer = f"<footer>{escape_html(footer_text) if footer_text else ''}{link}</footer>"

    def header(title: str) -> str:
        return f"""
    <header>
      <div><h1>{escape_html(title)}</h1><p class="sub">{escape_html(ws.subtitle)}</p></div>
      <div class="meta">Worksheet ID<br><strong>{escape_html(ws.id)}</strong></div>
    </header>"""

    answer_line = '<span class="answer-line" aria-hidden="true"></span>'
    items = "\n".join(
        "<li><div>"
        + escape_html(q.prompt)
        + _choice_line(q)
        + ("" if q.kind == "choice" else answer_line)
        + "</div></li>"
        for q in ws.questions
    )
    name_line = "" if show_name_line is False else '<div class="name"><span>Name:</span><span>Date:</span></div>'
    body = f"""<section class="sheet">{header(ws.title)}
    {name_line}
    <ol class="questions cols-{cols}">{items}</ol>{footer}</section>"""
    if include_answer_key is not False:
        keys = "".join(f"<li>{escape_html(q.answer)}</li>" for q in ws.questions)
        key_title = f"{ws.title}: answer key"
        body += f"""<section class="sheet page-break">{header(key_title)}
      <ol class="key">{keys}</ol>{footer}</section>"""
    if include_solutions:
        blocks = []
        for i, q in enumerate(ws.questions):
            parts = []
            for st in q.solution:
                math_html = ' <span class="math">' + escape_html(st.math) + "</span>" if st.math else ""
                parts.append("<p>" + escape_html(st.text) + math_html + "</p>")
            blocks.append(
                '<div class="solution"><h2>'
                + f"{i + 1}. "
                + escape_html(q.prompt)
                + "</h2>"
                + "".join(parts)
                + "<p><strong>Answer: "
                + escape_html(q.answer)
                + "</strong></p></div>"
            )
        solutions_title = f"{ws.title}: worked solutions"
        body += (
            '<section class="sheet page-break">'
            + header(solutions_title)
            + "\n      "
            + "".join(blocks)
            + footer
            + "</section>"
        )
    return f"""<!DOCTYPE html>
<html lang="{escape_html(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{escape_html(ws.title)} ({escape_html(ws.id)})</title>
<style>{_css(paper)}</style>
</head>
<body>
{body}
</body>
</html>"""
