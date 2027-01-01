import re
from pathlib import Path
from ebooklib import epub
from docx import Document
from docx.shared import Pt, Inches
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, PageBreak
from reportlab.lib.utils import ImageReader
from PIL import Image as PILImage
import io

def _paras(text):
    for block in text.split("\n\n"):
        block = block.strip()
        if not block: continue
        if block.startswith("# "): yield ("title", block[2:].strip())
        elif block.startswith("### Chapter"): yield ("chapter", block)
        elif block.startswith("## "): yield ("heading", block[3:].strip())
        else: yield ("body", block)

def to_epub(spec, text, cover, illus, path):
    b = epub.EpubBook(); b.set_identifier(f"slife-{spec.title.lower().replace(' ', '-')}")
    b.set_title(spec.title); b.set_language("en"); b.add_author("Slife Strife")
    b.set_cover("cover.png", open(cover, "rb").read())
    chapters = []; toc = []
    for kind, t in _paras(text):
        if kind in ("chapter", "heading"):
            ch = epub.EpubHtml(title=t, file_name=f"ch_{len(chapters)}.xhtml", lang="en")
            ch.content = f"<h1>{t}</h1><p>{spec.title}</p>"
            b.add_item(ch); chapters.append(ch); toc.append(ch)
        elif kind == "body":
            if chapters: chapters[-1].content += f"<p>{t}</p>"
    b.toc = tuple(toc); b.spine = ["nav", "cover"] + chapters
    b.add_item(epub.EpubNcx()); b.add_item(epub.EpubNav())
    epub.write_epub(path, b)

def to_pdf(spec, text, cover, illus, path):
    doc = SimpleDocTemplate(str(path), pagesize=LETTER, leftMargin=inch, rightMargin=inch, topMargin=inch, bottomMargin=inch,
                            title=spec.title, author="Slife Strife")
    styles = getSampleStyleSheet()
    title = ParagraphStyle("T", parent=styles["Title"], fontSize=28, spaceAfter=24)
    body = ParagraphStyle("B", parent=styles["Normal"], fontSize=12, leading=18, alignment=TA_JUSTIFY, spaceAfter=12)
    head = ParagraphStyle("H", parent=styles["Heading1"], fontSize=16, alignment=TA_CENTER, spaceBefore=18, spaceAfter=12)
    flow = [Paragraph(spec.title, title), Paragraph("by Slife Strife", body)]
    if Path(cover).exists():
        im = PILImage.open(cover); buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG"); buf.seek(0)
        flow.append(RLImage(buf, width=4.5 * inch, height=3.375 * inch)); flow.append(Spacer(1, 18))
    for kind, t in _paras(text):
        if kind == "title": continue
        if kind in ("chapter", "heading"): flow.append(Paragraph(t, head))
        elif kind == "body": flow.append(Paragraph(t.replace("&", "&amp;").replace("<", "&lt;"), body))
    doc.build(flow)

def to_docx(spec, text, cover, illus, path):
    d = Document()
    d.styles["Normal"].font.size = Pt(12)
    d.add_heading(spec.title, 0); d.add_paragraph("by Slife Strife")
    if Path(cover).exists(): d.add_picture(str(cover), width=Inches(4.5))
    for kind, t in _paras(text):
        if kind == "title": continue
        if kind in ("chapter", "heading"): d.add_heading(t, level=1)
        else: d.add_paragraph(t)
    d.save(path)

def export_all(spec, text, cover, illus, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    slug = spec.title.lower().replace(" ", "_")
    files = {}
    files["epub"] = str(out / f"{slug}.epub"); to_epub(spec, text, cover, illus, files["epub"])
    files["pdf"] = str(out / f"{slug}.pdf"); to_pdf(spec, text, cover, illus, files["pdf"])
    files["docx"] = str(out / f"{slug}.docx"); to_docx(spec, text, cover, illus, files["docx"])
    return files

def validate(files):
    return {k: (Path(v).exists() and Path(v).stat().st_size > 0) for k, v in files.items()}