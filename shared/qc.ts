import { AI_PHRASES, CANNED_FILLER_LINES } from './catalogs';
import type { BookSpec, QCResult } from './types';

const STOP_WORDS = new Set([
  'the', 'and', 'of', 'to', 'a', 'in', 'is', 'it', 'she', 'her', 'he', 'his',
  'was', 'that', 'with', 'for', 'on', 'as', 'at', 'be', 'had', 'not', 'from',
  'by', 'or', 'an', 'this', 'they', 'are', 'but', 'you', 'all', 'we', 'one',
]);

export function wordCount(text: string | null | undefined): number {
  const cleaned = (text || '').trim();
  return cleaned ? cleaned.split(/\s+/).length : 0;
}

export function endsCleanly(text: string | null | undefined): boolean {
  let t = (text || '').trimEnd();
  if (!t) return false;
  t = t.replace(/["'\u201d\u2019)*_\s]+$/g, '');
  return Boolean(t) && /[.?!\u2026]$/.test(t);
}

export function trimToLastSentence(text: string): string {
  const trimmed = (text || '').trim();
  if (!trimmed) return '';
  if (endsCleanly(trimmed)) return trimmed;
  const match = trimmed.match(/^(.*[.?!\u2026]["'\u201d\u2019)]*)/s);
  return match ? match[1].trim() : trimmed;
}

export function runQC(
  text: string,
  spec: Pick<BookSpec, 'title' | 'characters' | 'generation_status' | 'target_words'>,
  bounds?: { minWords?: number; maxWords?: number }
): QCResult {
  const issues: string[] = [];
  const wc = wordCount(text);
  const minW = bounds?.minWords ?? Math.floor((spec.target_words || 10000) * 0.85);
  const maxW = bounds?.maxWords ?? Math.floor((spec.target_words || 25000) * 1.25);

  if (wc < minW) {
    issues.push(`WORD COUNT: ${wc.toLocaleString()} < target floor ${minW.toLocaleString()}`);
  }
  if (wc > maxW * 1.15) {
    issues.push(`WORD COUNT: ${wc.toLocaleString()} > max ${maxW.toLocaleString()}`);
  }

  const lower = text.toLowerCase();
  const tokens = lower.match(/[a-z']+/g) || [];
  const counts = new Map<string, number>();
  for (const w of tokens) {
    counts.set(w, (counts.get(w) || 0) + 1);
  }
  const top = [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12);
  for (const [w, c] of top) {
    if (c > wc * 0.05 && !STOP_WORDS.has(w)) {
      issues.push(`REPETITION: '${w}' ×${c}`);
    }
  }

  let aiPhraseHits = 0;
  for (const p of AI_PHRASES) {
    if (lower.includes(p)) {
      aiPhraseHits += 1;
      issues.push(`AI-STYLE PHRASE: '${p}'`);
    }
  }

  const sents = text
    .split(/[.!?]+/)
    .map((s) => s.trim())
    .filter((s) => wordCount(s) > 3);
  let avgSentenceWords = 0;
  let sentenceSpread = 0;
  if (sents.length > 0) {
    const lens = sents.map((s) => wordCount(s));
    const minLen = Math.min(...lens);
    const maxLen = Math.max(...lens);
    sentenceSpread = maxLen - minLen;
    avgSentenceWords = Math.round((lens.reduce((a, b) => a + b, 0) / lens.length) * 10) / 10;
    if (sentenceSpread < 4) {
      issues.push('READABILITY: sentence lengths too uniform');
    }
  }

  const chapterChunks = text.split(/^#{2,3}\s*Chapter[^\n]*$/m).slice(1);
  let truncatedChapters = 0;
  chapterChunks.forEach((raw, idx) => {
    const body = raw.split('\n---\n')[0].trim();
    if (body && !endsCleanly(body)) {
      truncatedChapters += 1;
      issues.push(`TRUNCATED: chapter ${idx + 1} ends mid-sentence`);
    }
  });

  let fillerHits = 0;
  for (const line of CANNED_FILLER_LINES) {
    const escaped = line.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const re = new RegExp(`(^|\\n)${escaped}\\s*(\\n|$)`);
    if (re.test(text)) {
      fillerHits += 1;
      issues.push(`FILLER: stand-alone canned line '${line}'`);
    }
  }

  if (spec.generation_status && spec.generation_status !== 'complete') {
    issues.push(`GENERATION: ${spec.generation_status}`);
  }

  if (!text.includes('Slife Strife')) {
    issues.push('AUTHOR: missing Slife Strife credit');
  }

  for (const c of spec.characters || []) {
    if (c.name && !text.includes(c.name)) {
      issues.push(`CHARACTER: ${c.name} never appears`);
    }
  }

  return {
    word_count: wc,
    issues,
    passed: issues.length === 0,
    metrics: {
      chapters_detected: chapterChunks.length,
      truncated_chapters: truncatedChapters,
      filler_hits: fillerHits,
      ai_phrase_hits: aiPhraseHits,
      avg_sentence_words: avgSentenceWords,
      sentence_spread: sentenceSpread,
    },
  };
}

export function formatQCReportMarkdown(title: string, r: QCResult): string {
  const lines = [
    '# Quality Assurance Report',
    '',
    `## ${title}: ${r.passed ? 'PASS' : 'ISSUES'} (${r.word_count.toLocaleString()} words)`,
    '',
    `- Chapters detected: ${r.metrics.chapters_detected}`,
    `- Truncated chapters: ${r.metrics.truncated_chapters}`,
    `- AI-style phrase hits: ${r.metrics.ai_phrase_hits}`,
    `- Canned filler hits: ${r.metrics.filler_hits}`,
    `- Avg sentence length: ${r.metrics.avg_sentence_words} words (spread ${r.metrics.sentence_spread})`,
    '',
  ];
  if (r.issues.length === 0) {
    lines.push('- No issues detected.');
  } else {
    for (const issue of r.issues) {
      lines.push(`- ${issue}`);
    }
  }
  return lines.join('\n') + '\n';
}
