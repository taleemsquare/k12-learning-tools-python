"""Printable K-12 math worksheets: self-contained HTML and PDF with answer keys and worked solutions.

Every worksheet has an ID that recreates it exactly, so a teacher can reprint the same
sheet or share it. PDF output needs the optional ``pdf`` extra (``pip install "taleemsquare[pdf]"``).
"""

from .html import RenderOptions, escape_html, render_worksheet_html
from .model import (
    Worksheet,
    WorksheetOptionsError,
    create_worksheet,
    encode_worksheet_id,
    parse_worksheet_id,
    worksheet_from_id,
)
from .pdf import render_worksheet_pdf, to_win_ansi

__all__ = [
    "RenderOptions",
    "Worksheet",
    "WorksheetOptionsError",
    "create_worksheet",
    "encode_worksheet_id",
    "escape_html",
    "parse_worksheet_id",
    "render_worksheet_html",
    "render_worksheet_pdf",
    "to_win_ansi",
    "worksheet_from_id",
]
