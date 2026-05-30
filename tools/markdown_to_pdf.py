#!/usr/bin/env python3
"""Small dependency-free Markdown to PDF renderer for lab documentation."""

from __future__ import annotations

import re
import sys
import textwrap
from pathlib import Path


PAGE_WIDTH = 595.28
PAGE_HEIGHT = 841.89
MARGIN_LEFT = 48
MARGIN_RIGHT = 48
MARGIN_TOP = 56
MARGIN_BOTTOM = 56
CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT


def escape_pdf_text(text: str) -> str:
    text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return text.encode("latin-1", "replace").decode("latin-1")


def clean_inline(text: str) -> str:
    return text.replace("`", "")


def wrap_text(text: str, size: float, indent: int = 0, code: bool = False) -> list[str]:
    width_factor = 0.56 if code else 0.50
    available = CONTENT_WIDTH - indent
    max_chars = max(20, int(available / (size * width_factor)))
    if not text:
        return [""]
    return textwrap.wrap(
        text,
        width=max_chars,
        replace_whitespace=False if code else True,
        drop_whitespace=not code,
        break_long_words=True,
        break_on_hyphens=False,
    ) or [""]


class PdfDocument:
    def __init__(self, title: str) -> None:
        self.title = title
        self.pages: list[list[str]] = []
        self.current: list[str] = []
        self.y = PAGE_HEIGHT - MARGIN_TOP
        self.page_number = 0
        self.new_page()

    def new_page(self) -> None:
        if self.current:
            self._add_footer()
        self.current = []
        self.pages.append(self.current)
        self.page_number += 1
        self.y = PAGE_HEIGHT - MARGIN_TOP
        if self.page_number > 1:
            self.add_text(self.title, "F2", 8, MARGIN_LEFT, PAGE_HEIGHT - 30)
            y = PAGE_HEIGHT - 38
            self.current.append(f"0.80 0.80 0.80 RG {MARGIN_LEFT:.2f} {y:.2f} m {PAGE_WIDTH - MARGIN_RIGHT:.2f} {y:.2f} l S")

    def _add_footer(self) -> None:
        footer = f"Pagina {self.page_number}"
        y = MARGIN_BOTTOM - 18
        self.current.append(f"0.80 0.80 0.80 RG {MARGIN_LEFT:.2f} {y:.2f} m {PAGE_WIDTH - MARGIN_RIGHT:.2f} {y:.2f} l S")
        self.add_text(footer, "F1", 8, MARGIN_LEFT, MARGIN_BOTTOM - 34)

    def ensure_space(self, needed: float) -> None:
        if self.y - needed < MARGIN_BOTTOM:
            self.new_page()

    def add_text(self, text: str, font: str, size: float, x: float, y: float) -> None:
        escaped = escape_pdf_text(text)
        self.current.append(f"BT /{font} {size:.2f} Tf {x:.2f} {y:.2f} Td ({escaped}) Tj ET")

    def add_line(
        self,
        text: str,
        font: str = "F1",
        size: float = 10,
        leading: float = 13,
        indent: int = 0,
        before: float = 0,
        after: float = 0,
        code: bool = False,
    ) -> None:
        wrapped = wrap_text(text, size=size, indent=indent, code=code)
        self.ensure_space(before + len(wrapped) * leading + after)
        self.y -= before
        for line in wrapped:
            self.add_text(line, font, size, MARGIN_LEFT + indent, self.y)
            self.y -= leading
        self.y -= after

    def add_blank(self, height: float = 8) -> None:
        self.ensure_space(height)
        self.y -= height

    def finish(self, output: Path) -> None:
        if self.current:
            self._add_footer()
        write_pdf(output, self.pages)


def render_markdown(markdown_path: Path, output_path: Path) -> None:
    lines = markdown_path.read_text(encoding="utf-8").splitlines()
    title = "Documentacao Ansible Lab"
    for line in lines:
        if line.startswith("# "):
            title = clean_inline(line[2:].strip())
            break

    pdf = PdfDocument(title=title)
    in_code = False
    code_buffer: list[str] = []

    def flush_code() -> None:
        nonlocal code_buffer
        if not code_buffer:
            return
        pdf.add_blank(3)
        for code_line in code_buffer:
            pdf.add_line(code_line.expandtabs(2), font="F3", size=8.2, leading=10.2, indent=14, code=True)
        pdf.add_blank(6)
        code_buffer = []

    for raw_line in lines:
        line = raw_line.rstrip()

        if line.startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                in_code = True
                code_buffer = []
            continue

        if in_code:
            code_buffer.append(line)
            continue

        if not line.strip():
            pdf.add_blank(7)
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            text = clean_inline(heading.group(2).strip())
            if level == 1:
                pdf.add_line(text, font="F2", size=20, leading=24, before=0, after=10)
            elif level == 2:
                pdf.add_line(text, font="F2", size=15, leading=19, before=11, after=5)
            elif level == 3:
                pdf.add_line(text, font="F2", size=12, leading=15, before=8, after=3)
            else:
                pdf.add_line(text, font="F2", size=10.5, leading=13, before=5, after=2)
            continue

        bullet = re.match(r"^\s*-\s+(.*)$", line)
        if bullet:
            pdf.add_line("- " + clean_inline(bullet.group(1).strip()), size=10, leading=13, indent=12)
            continue

        numbered = re.match(r"^\s*(\d+)\.\s+(.*)$", line)
        if numbered:
            pdf.add_line(f"{numbered.group(1)}. {clean_inline(numbered.group(2).strip())}", size=10, leading=13, indent=12)
            continue

        pdf.add_line(clean_inline(line.strip()), size=10, leading=13)

    flush_code()
    pdf.finish(output_path)


def write_pdf(output: Path, pages: list[list[str]]) -> None:
    objects: list[bytes] = []

    def add_object(data: str | bytes) -> int:
        if isinstance(data, str):
            data = data.encode("latin-1", "replace")
        objects.append(data)
        return len(objects)

    catalog_id = add_object("<< /Type /Catalog /Pages 2 0 R >>")
    pages_id = add_object(b"")
    font_regular_id = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    font_bold_id = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    font_mono_id = add_object("<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")

    page_ids: list[int] = []
    for page in pages:
        stream = "\n".join(page).encode("latin-1", "replace")
        content_id = add_object(b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream")
        page_obj = (
            f"<< /Type /Page /Parent {pages_id} 0 R "
            f"/MediaBox [0 0 {PAGE_WIDTH:.2f} {PAGE_HEIGHT:.2f}] "
            f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R /F3 {font_mono_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        )
        page_ids.append(add_object(page_obj))

    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as fh:
        fh.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for index, obj in enumerate(objects, start=1):
            offsets.append(fh.tell())
            fh.write(f"{index} 0 obj\n".encode("ascii"))
            fh.write(obj)
            fh.write(b"\nendobj\n")
        xref_offset = fh.tell()
        fh.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        fh.write(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            fh.write(f"{offset:010d} 00000 n \n".encode("ascii"))
        fh.write(
            (
                "trailer\n"
                f"<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
                "startxref\n"
                f"{xref_offset}\n"
                "%%EOF\n"
            ).encode("ascii")
        )


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: markdown_to_pdf.py input.md output.pdf", file=sys.stderr)
        return 2
    render_markdown(Path(sys.argv[1]), Path(sys.argv[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
