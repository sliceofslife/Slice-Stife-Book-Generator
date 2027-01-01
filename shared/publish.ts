import { GENRE_BISAC } from './catalogs';
import type { BookSpec, PublishPack } from './types';

export function makeBlurb(spec: BookSpec, summaries: string[] = []): string {
  const title = spec.title || 'Untitled';
  const genre = spec.genre || 'Fiction';
  const niche = spec.niche || '';
  const cast = (spec.characters || [])
    .slice(0, 4)
    .map((c) => c.name)
    .filter(Boolean)
    .join(', ');

  let hook = '';
  if (summaries.length > 0 && summaries[0].trim()) {
    hook = summaries[0].trim().slice(0, 180).replace(/\.+$/, '') + '.';
  } else if (spec.premise) {
    hook = spec.premise.slice(0, 180).replace(/\.+$/, '') + '.';
  } else if (niche) {
    hook = `A ${niche.toLowerCase()} story that does not let go.`;
  }

  return [
    `${title} is a ${genre.toLowerCase()} for readers who want atmosphere, momentum, and a finish that earns its quiet.`,
    hook,
    spec.narrator ? `Told through the voice of ${spec.narrator}.` : '',
    cast ? `Featuring ${cast}.` : '',
    'Original work from Slife Strife Publishing.',
  ]
    .filter(Boolean)
    .join(' ');
}

export function makeKeywords(spec: BookSpec): string[] {
  const base = [
    spec.genre || 'fiction',
    spec.niche || '',
    'ebook',
    'independent author',
    'Slife Strife',
  ];
  for (const c of (spec.characters || []).slice(0, 3)) {
    if (c.role) base.push(c.role);
  }
  const out: string[] = [];
  const seen = new Set<string>();
  for (const raw of base) {
    const k = raw.replace(/\s+/g, ' ').trim().toLowerCase();
    if (k && !seen.has(k) && k.length < 50) {
      seen.add(k);
      out.push(k);
    }
  }
  return out.slice(0, 7);
}

export function makeCoverBrief(spec: BookSpec): string {
  const style = spec.visual_style || 'moody, high-contrast, marketable ebook cover';
  return [
    `Cover brief for '${spec.title}':`,
    `- Genre: ${spec.genre} / ${spec.niche}`,
    `- Visual direction: ${style}`,
    `- Title treatment: large, readable at thumbnail; author 'Slife Strife' smaller beneath`,
    `- Avoid clutter; one strong focal image; leave space for Kindle store crop`,
  ].join('\n');
}

export function makePublishChecklist(spec: BookSpec, hasCover: boolean): string {
  return [
    `# Publish checklist — ${spec.title}`,
    '',
    '## Files',
    '- [ ] EPUB present: export available',
    '- [ ] PDF present: print preview available',
    '- [ ] DOCX present: export available',
    `- [ ] Cover image reviewed (${hasCover ? 'generated' : 'pending'})`,
    '',
    '## Metadata',
    `- [ ] Title: ${spec.title}`,
    '- [ ] Author: Slife Strife',
    `- [ ] Genre: ${spec.genre}`,
    '- [ ] Blurb finalized',
    '- [ ] Keywords (7): set',
    '- [ ] BISAC / categories chosen',
    '',
    '## KDP / store',
    '- [ ] Manuscript uploaded',
    '- [ ] Cover uploaded (JPEG/TIFF as required)',
    '- [ ] Pricing and territories set',
    '- [ ] Preview checked on phone + tablet',
    '- [ ] ISBN / free KDP ISBN decision',
    '',
    '## Quality',
    '- [ ] QC report PASS',
    '- [ ] Continuity notes reviewed',
    '- [ ] Sample read of chapters 1, midpoint, ending',
  ].join('\n');
}

export function buildPublishPack(spec: BookSpec, summaries: string[] = [], hasCover = false): PublishPack {
  const bisac = GENRE_BISAC[spec.genre] || ['FIC000000'];
  return {
    title: spec.title,
    author: 'Slife Strife',
    genre: spec.genre,
    niche: spec.niche,
    blurb: makeBlurb(spec, summaries),
    keywords: makeKeywords(spec),
    bisac,
    cover_brief: makeCoverBrief(spec),
    checklist_md: makePublishChecklist(spec, hasCover),
    word_count: spec.word_count,
    narrator: spec.narrator,
  };
}
