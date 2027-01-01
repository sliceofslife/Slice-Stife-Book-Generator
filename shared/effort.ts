import {
  API_PROFILES,
  DEFAULT_BAND,
  DETAIL_MAP,
  GENRE_LENGTH_BANDS,
  LENGTH_MULT,
  POLISH_MAP,
  RESEARCH_MAP,
} from './catalogs';
import type { EffortEstimate, EffortResolved, EffortSettings } from './types';

export function clampEffort(level: number): number {
  return Math.max(0, Math.min(4, Math.round(Number(level) || 0)));
}

export function genreBand(genre: string): [number, number] {
  if (!genre) return DEFAULT_BAND;
  if (GENRE_LENGTH_BANDS[genre]) return GENRE_LENGTH_BANDS[genre];
  const g = genre.toLowerCase();
  for (const [k, v] of Object.entries(GENRE_LENGTH_BANDS)) {
    if (k.toLowerCase().includes(g) || g.includes(k.toLowerCase())) {
      return v;
    }
  }
  return DEFAULT_BAND;
}

export function resolveEffort(
  length: number,
  detail: number,
  polish: number,
  research: number,
  genre?: string,
  segmentWords = 900
): EffortResolved {
  const l = clampEffort(length);
  const d = clampEffort(detail);
  const p = clampEffort(polish);
  const r = clampEffort(research);

  const [lo, hi] = genreBand(genre || '');
  const mid = Math.floor((lo + hi) / 2);
  let targetWords = Math.floor(mid * LENGTH_MULT[l]);
  if (l >= 2) {
    targetWords = Math.max(targetWords, lo);
  } else {
    targetWords = Math.max(targetWords, Math.max(12000, Math.floor(lo * 0.5)));
  }

  const chapters = targetWords < 35000 ? 12 : targetWords < 55000 ? 14 : 16;
  const wordsCh = Math.max(900, Math.floor(targetWords / chapters));
  const segWords = Math.max(300, segmentWords || 900);
  const segmentsPerCh = Math.max(1, Math.ceil(wordsCh / segWords));
  const maxTokens = Math.floor(segWords * 1.6) + 200;

  const D = DETAIL_MAP[d];
  const P = POLISH_MAP[p];
  const R = RESEARCH_MAP[r];

  const callsPerCh = segmentsPerCh + (P.polish ? Math.max(1, Math.ceil(wordsCh / 700)) : 0);
  const totalCalls = 1 + chapters * callsPerCh + chapters + (P.continuity ? 1 : 0) + 1;

  return {
    length_level: l,
    detail_level: d,
    polish_level: p,
    research_level: r,
    genre: genre || '',
    band_low: lo,
    band_high: hi,
    words_per_chapter: wordsCh,
    max_tokens: maxTokens,
    segments_per_chapter: segmentsPerCh,
    expand_passes: D.expand_passes,
    expand_chapters: D.expand_passes > 0,
    polish: P.polish,
    continuity: P.continuity,
    live_research: R.live,
    chapters,
    target_words: targetWords,
    qc_floor: Math.floor(targetWords * 0.85),
    estimated_calls: totalCalls,
    labels: {
      length: `~${targetWords.toLocaleString()} words (${chapters} ch × ~${wordsCh.toLocaleString()})`,
      detail: D.label,
      polish: P.label,
      research: R.label,
    },
  };
}

export function estimateMinutes(
  resolved: EffortResolved,
  settings: Pick<EffortSettings, 'pacing' | 'otpm_wait_seconds' | 'llm_backend'>,
  configuredBackends: string[] = []
): EffortEstimate {
  const active =
    settings.llm_backend === 'template'
      ? ['template']
      : configuredBackends.length > 0
        ? configuredBackends
        : ['gemini'];

  const nonTemplate = active.filter((b) => b && b !== 'template');
  const nBackends = nonTemplate.length;
  const profiles = (nonTemplate.length ? nonTemplate : ['template']).map(
    (b) => API_PROFILES[b] || API_PROFILES.openrouter
  );
  const primary = profiles[0];

  let baseWait = 0;
  if (primary.otpm !== null) {
    if (settings.pacing === 'auto') {
      baseWait = ({ gemini: 1, groq: 8, openrouter: 4, openai: 2, together: 4 } as Record<string, number>)[
        nonTemplate[0] || 'gemini'
      ] ?? 2;
    } else {
      baseWait = Number.isFinite(settings.otpm_wait_seconds)
        ? settings.otpm_wait_seconds
        : primary.wait_between;
    }
  }

  const waitScale = nBackends <= 1 ? 1.0 : nBackends === 2 ? 0.92 : 0.85;
  const wait = baseWait * waitScale;
  const perCall = primary.seconds_per_call;
  const calls = resolved.estimated_calls;

  const heavyRaw =
    resolved.chapters * resolved.segments_per_chapter +
    (resolved.polish ? resolved.chapters * Math.max(1, Math.ceil(resolved.words_per_chapter / 700)) : 0);
  const heavy = Math.min(heavyRaw, calls);
  const light = Math.max(0, calls - heavy);

  const seconds =
    primary.otpm === null
      ? calls * 0.05
      : heavy * (perCall + wait) + light * (perCall + Math.min(wait, 10));
  const minutes = Math.max(primary.otpm === null ? 0.1 : 1.0, seconds / 60);

  const apisHint =
    settings.llm_backend === 'template'
      ? 'Template offline mode (no API calls)'
      : nBackends <= 0
        ? 'No server AI key configured — falls back to template mode'
        : nBackends === 1
          ? `Using server backend (${nonTemplate[0]})`
          : `Using ${nBackends} server backends (${nonTemplate.join(' + ')})`;

  const loMin = primary.otpm === null ? '<1' : String(Math.max(1, Math.round(minutes * 0.85)));
  const hiMin = primary.otpm === null ? '1' : String(Math.max(1, Math.round(minutes * 1.35)));

  return {
    backends: active,
    minutes_low: Math.round(minutes * 0.85 * 10) / 10,
    minutes_high: Math.round(minutes * 1.35 * 10) / 10,
    minutes: Math.round(minutes * 10) / 10,
    calls,
    target_words: resolved.target_words,
    qc_floor: resolved.qc_floor,
    apis_suggested: 2,
    apis_configured: nBackends,
    apis_hint: apisHint,
    summary: `~${loMin}–${hiMin} min · ~${resolved.target_words.toLocaleString()} words (floor ${resolved.qc_floor.toLocaleString()}) · ~${calls} model calls · pause ${Math.round(wait)}s · ${apisHint}`,
  };
}

export function applyEffortToSettings(
  current: EffortSettings,
  resolved: EffortResolved
): EffortSettings {
  return {
    ...current,
    expand_chapters: resolved.expand_chapters,
    expand_passes: resolved.expand_passes,
    words_per_book_min: resolved.qc_floor,
    words_per_book_max: Math.floor(resolved.target_words * 1.25),
    chapters_per_book: resolved.chapters,
    effort_length: resolved.length_level,
    effort_detail: resolved.detail_level,
    effort_polish: resolved.polish_level,
    effort_research: resolved.research_level,
    chapter_max_tokens: resolved.max_tokens,
    chapter_target_words: resolved.words_per_chapter,
    do_polish: resolved.polish,
    do_continuity: resolved.continuity,
    live_research: resolved.live_research,
    qc_floor: resolved.qc_floor,
    target_words: resolved.target_words,
  };
}
