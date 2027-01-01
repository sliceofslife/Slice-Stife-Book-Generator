"""Manuscript export helpers. Keep the existing export_all API."""
import re
import html
import zipfile
from pathlib import Path
from ebooklib import epub
from docx import Document
from docx.shared import Pt, Inches
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage
from PIL import Image as PILImage
import io


def _paras(text):
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block:
            continue
        if block.startswith("# "):
            yield "title", block[2:].strip()
        elif re.match(r"^#{1,6}\s+Chapter\b", block, re.I):
            yield "chapter", re.sub(r"^#{1,6}\s+", "", block)
        elif block.startswith("## "):
            yield "heading", block[3:].strip()
        else:
            yield "body", block


def _safe(text):
    return html.escape(str(text), quote=True)


def to_epub(spec, text, cover, illus, path):
    b = epub.EpubBook()
    b.set_identifier("slife-" + re.sub(r"[^a-z0-9-]+", "-", spec.title.lower()).strip("-"))
    b.set_title(spec.title)
    b.set_language("en")
    b.add_author("Slife Strife")
    if cover and Path(cover).is_file():
        b.set_cover("cover.png", Path(cover).read_bytes())
    chapters = []
    current = None
    for kind, value in _paras(text):
        if kind == "title":
            continue
        if kind in ("chapter", "heading"):
            current = epub.EpubHtml(title=value, file_name=f"ch_{len(chapters)+1}.xhtml", lang="en")
            current.content = f"<h1>{_safe(value)}</h1>"
            b.add_item(current)
            chapters.append(current)
        elif kind == "body":
            if current is None:
                current = epub.EpubHtml(title="Introduction", file_name="intro.xhtml", lang="en")
                current.content = "<h1>Introduction</h1>"
                b.add_item(current)
                chapters.append(current)
            current.content += "<p>" + "<br/>".join(_safe(line) for line in value.splitlines()) + "</p>"
    if not chapters:
        raise ValueError("Cannot export an empty manuscript")
    b.toc = tuple(chapters)
    b.spine = ["nav", *chapters]
    b.add_item(epub.EpubNcx())
    b.add_item(epub.EpubNav())
    epub.write_epub(str(path), b)


def to_pdf(spec, text, cover, illus, path):
    doc = SimpleDocTemplate(str(path), pagesize=LETTER, leftMargin=inch, rightMargin=inch,
                            topMargin=inch, bottomMargin=inch, title=spec.title, author="Slife Strife")
    styles = getSampleStyleSheet()
    title = ParagraphStyle("BookTitle", parent=styles["Title"], fontSize=28, spaceAfter=24)
    body = ParagraphStyle("BookBody", parent=styles["Normal"], fontSize=12, leading=18,
                          alignment=TA_JUSTIFY, spaceAfter=12)
    head = ParagraphStyle("BookHeading", parent=styles["Heading1"], fontSize=16,
                          alignment=TA_CENTER, spaceBefore=18, spaceAfter=12)
    flow = [Paragraph(_safe(spec.title), title), Paragraph("by Slife Strife", body)]
    if cover and Path(cover).is_file():
        im = PILImage.open(cover)
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG")
        buf.seek(0)
        flow.extend([RLImage(buf, width=4.5 * inch, height=3.375 * inch), Spacer(1, 18)])
    for kind, value in _paras(text):
        if kind == "title":
            continue
        if kind in ("chapter", "heading"):
            flow.append(Paragraph(_safe(value), head))
        else:
            flow.append(Paragraph(_safe(value).replace("\n", "<br/>"), body))
    doc.build(flow)


def to_docx(spec, text, cover, illus, path):
    d = Document()
    d.styles["Normal"].font.size = Pt(12)
    d.add_heading(spec.title, 0)
    d.add_paragraph("by Slife Strife")
    if cover and Path(cover).is_file():
        d.add_picture(str(cover), width=Inches(4.5))
    for kind, value in _paras(text):
        if kind == "title":
            continue
        if kind in ("chapter", "heading"):
            d.add_heading(value, level=1)
        else:
            d.add_paragraph(value)
    d.save(path)


def export_all(spec, text, cover, illus, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9_-]+", "_", spec.title.lower()).strip("_") or "book"
    files = {kind: str(out / f"{slug}.{kind}") for kind in ("epub", "pdf", "docx")}
    to_epub(spec, text, cover, illus, files["epub"])
    to_pdf(spec, text, cover, illus, files["pdf"])
    to_docx(spec, text, cover, illus, files["docx"])
    return files


def validate(files):
    results = {}
    for kind, filename in files.items():
        path = Path(filename)
        valid = path.is_file() and path.stat().st_size > 0
        if valid and kind in ("epub", "docx"):
            valid = zipfile.is_zipfile(path)
            if valid:
                with zipfile.ZipFile(path) as archive:
                    names = set(archive.namelist())
                    valid = archive.testzip() is None and (
                        "mimetype" in names if kind == "epub" else "word/document.xml" in names
                    )
        elif valid and kind == "pdf":
            with path.open("rb") as stream:
                valid = stream.read(5) == b"%PDF-"
        results[kind] = valid
    return results
