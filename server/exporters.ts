import JSZip from 'jszip';
import { Document, HeadingLevel, Packer, Paragraph, TextRun } from 'docx';
import type { GeneratedBook } from '../shared/types';
import { exportDiagnosticBundle } from './blackbox';

function escapeXml(str: string): string {
  return (str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

export async function buildEpubBuffer(book: GeneratedBook): Promise<Buffer> {
  const zip = new JSZip();
  zip.file('mimetype', 'application/epub+zip', { compression: 'STORE' });

  zip.folder('META-INF')!.file(
    'container.xml',
    `<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>`
  );

  const oebps = zip.folder('OEBPS')!;
  oebps.file(
    'style.css',
    `body { font-family: Georgia, serif; line-height: 1.6; margin: 1.2em; color: #1f1b16; }
h1, h2, h3 { font-family: Georgia, serif; text-align: center; }
h1 { margin-top: 2em; }
p { text-indent: 1.2em; margin: 0 0 0.6em 0; }
.title-page { text-align: center; margin-top: 30%; }
.byline { text-align: center; font-style: italic; margin-top: 1em; }`
  );

  const manifestItems: string[] = [
    '<item id="css" href="style.css" media-type="text/css"/>',
    '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
    '<item id="title" href="title.xhtml" media-type="application/xhtml+xml"/>',
  ];
  const spineItems: string[] = ['<itemref idref="title"/>'];
  const navLinks: string[] = ['<li><a href="title.xhtml">Title Page</a></li>'];

  oebps.file(
    'title.xhtml',
    `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head><title>${escapeXml(book.spec.title)}</title><link rel="stylesheet" href="style.css"/></head>
<body>
  <div class="title-page">
    <h1>${escapeXml(book.spec.title)}</h1>
    <p class="byline">by Slife Strife</p>
    <p class="byline">${escapeXml(book.spec.genre)} — ${escapeXml(book.spec.niche)}</p>
  </div>
</body>
</html>`
  );

  book.chapters.forEach((ch) => {
    const id = `ch${String(ch.number).padStart(2, '0')}`;
    const href = `${id}.xhtml`;
    manifestItems.push(`<item id="${id}" href="${href}" media-type="application/xhtml+xml"/>`);
    spineItems.push(`<itemref idref="${id}"/>`);
    navLinks.push(`<li><a href="${href}">Chapter ${ch.number}: ${escapeXml(ch.title)}</a></li>`);

    const paras = ch.body
      .split(/\n{2,}/)
      .map((p) => p.trim())
      .filter(Boolean)
      .map((p) => `<p>${escapeXml(p)}</p>`)
      .join('\n  ');

    oebps.file(
      href,
      `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head><title>Chapter ${ch.number}: ${escapeXml(ch.title)}</title><link rel="stylesheet" href="style.css"/></head>
<body>
  <h3>Chapter ${ch.number}</h3>
  <h2>${escapeXml(ch.title)}</h2>
  ${paras}
</body>
</html>`
    );
  });

  if (book.illustrations?.coverSvg) {
    manifestItems.push('<item id="cover-svg" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/>');
    oebps.file('cover.svg', book.illustrations.coverSvg);
  }

  manifestItems.push('<item id="about" href="about.xhtml" media-type="application/xhtml+xml"/>');
  spineItems.push('<itemref idref="about"/>');
  oebps.file(
    'about.xhtml',
    `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml">
<head><title>About the Author</title><link rel="stylesheet" href="style.css"/></head>
<body>
  <h2>About the Author</h2>
  <p>Slife Strife is committed to pursuing the highest standards of book development. Quality takes priority over quantity. Every publication is developed with careful attention to originality, storytelling, presentation, and the reader's experience.</p>
</body>
</html>`
  );

  oebps.file(
    'nav.xhtml',
    `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>Table of Contents</title><link rel="stylesheet" href="style.css"/></head>
<body>
  <nav epub:type="toc">
    <h1>Contents</h1>
    <ol>
      ${navLinks.join('\n      ')}
      <li><a href="about.xhtml">About the Author</a></li>
    </ol>
  </nav>
</body>
</html>`
  );

  const uid = escapeXml(book.spec.id || `slife-${Date.now()}`);
  oebps.file(
    'content.opf',
    `<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">${uid}</dc:identifier>
    <dc:title>${escapeXml(book.spec.title)}</dc:title>
    <dc:creator>Slife Strife</dc:creator>
    <dc:language>en</dc:language>
    <dc:description>${escapeXml(book.publish_pack.blurb)}</dc:description>
    <meta property="dcterms:modified">${new Date().toISOString().replace(/\.\d+Z$/, 'Z')}</meta>
  </metadata>
  <manifest>
    ${manifestItems.join('\n    ')}
  </manifest>
  <spine>
    ${spineItems.join('\n    ')}
  </spine>
</package>`
  );

  return zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' });
}

export async function buildDocxBuffer(book: GeneratedBook): Promise<Buffer> {
  const children: Paragraph[] = [
    new Paragraph({
      text: book.spec.title,
      heading: HeadingLevel.TITLE,
      spacing: { after: 200 },
    }),
    new Paragraph({
      children: [new TextRun({ text: `by Slife Strife — ${book.spec.narrator}`, italics: true })],
      spacing: { after: 400 },
    }),
  ];

  if (book.spec.premise) {
    children.push(
      new Paragraph({
        children: [new TextRun({ text: book.spec.premise, italics: true })],
        spacing: { after: 400 },
      })
    );
  }

  for (const ch of book.chapters) {
    children.push(
      new Paragraph({
        text: `Chapter ${ch.number}: ${ch.title}`,
        heading: HeadingLevel.HEADING_1,
        pageBreakBefore: ch.number > 1,
        spacing: { before: 240, after: 200 },
      })
    );
    const paras = ch.body
      .split(/\n{2,}/)
      .map((p) => p.trim())
      .filter(Boolean);
    for (const p of paras) {
      children.push(
        new Paragraph({
          children: [new TextRun({ text: p, font: 'Georgia', size: 22 })],
          spacing: { after: 160, line: 276 },
        })
      );
    }
  }

  children.push(
    new Paragraph({
      text: 'About the Author',
      heading: HeadingLevel.HEADING_1,
      pageBreakBefore: true,
      spacing: { before: 240, after: 200 },
    }),
    new Paragraph({
      children: [
        new TextRun({
          text: "Slife Strife is committed to pursuing the highest standards of book development. Quality takes priority over quantity. Every publication is developed with careful attention to originality, storytelling, presentation, and the reader's experience.",
          font: 'Georgia',
          size: 22,
        }),
      ],
    })
  );

  const doc = new Document({
    sections: [{ properties: {}, children }],
  });
  return Packer.toBuffer(doc);
}

export async function buildPublishPackZip(book: GeneratedBook): Promise<Buffer> {
  const zip = new JSZip();
  const safe = book.spec.title.toLowerCase().replace(/[^a-z0-9_-]+/g, '_').replace(/^_|_$/g, '') || 'book';

  const [epubBuf, docxBuf] = await Promise.all([buildEpubBuffer(book), buildDocxBuffer(book)]);
  zip.file(`${safe}.epub`, epubBuf);
  zip.file(`${safe}.docx`, docxBuf);
  zip.file(`${safe}.md`, book.manuscript);
  zip.file('blurb.txt', book.publish_pack.blurb);
  zip.file('keywords.txt', book.publish_pack.keywords.join('\n'));
  zip.file('cover_brief.txt', book.publish_pack.cover_brief);
  zip.file('publish_checklist.md', book.publish_pack.checklist_md);
  zip.file('kdp_metadata.json', JSON.stringify(book.publish_pack, null, 2));
  zip.file('market_research_report.md', book.research.report_markdown);
  zip.file('qa_report.md', book.diagnostics.quality_report_md);
  zip.file('generation_report.md', book.diagnostics.generation_report_md);
  zip.file('diagnostic_report.md', exportDiagnosticBundle(book.spec.title, book.diagnostics));

  if (book.illustrations) {
    const illDir = zip.folder('illustrations')!;
    illDir.file('cover.svg', book.illustrations.coverSvg);
    illDir.file('art_brief.json', JSON.stringify(book.illustrations.brief, null, 2));
    for (const asset of book.illustrations.chapters) {
      illDir.file(`chapter_${String(asset.index).padStart(2, '0')}.svg`, asset.svg);
    }
    if (book.illustrations.printPersonality) {
      illDir.file('print_personality.txt', book.illustrations.printPersonality);
    }
  }

  return zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' });
}
