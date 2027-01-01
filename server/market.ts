import crypto from 'node:crypto';
import { GENRES, NICHES } from '../shared/catalogs';
import { genreBand } from '../shared/effort';
import type { BookBible, MarketResearchResult, NicheCandidate } from '../shared/types';
import { callLLMWithFallback, configuredRemoteBackends } from './llm';

function seededShuffle<T>(arr: T[], seed: number): T[] {
  const copy = [...arr];
  let s = seed >>> 0;
  const rand = () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 0x100000000;
  };
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

function rotationSeed(bible?: BookBible): number {
  const day = new Date().toISOString().slice(0, 10);
  const used = (bible?.books || [])
    .flatMap((b) => [b.title, b.niche])
    .filter(Boolean)
    .sort()
    .slice(0, 20)
    .join('|');
  const hash = crypto.createHash('sha1').update(`${day}:${used}`).digest('hex');
  return parseInt(hash.slice(0, 8), 16);
}

async function fetchJsonWithTimeout(url: string, timeoutMs = 6000): Promise<unknown> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      headers: {
        'User-Agent': 'SlifeStrifePublishing/1.6',
        Accept: 'application/json',
      },
      signal: controller.signal,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

export async function fetchOpenLibrary(genre: string, limit = 8) {
  const subjectMap: Record<string, string> = {
    'Mystery & Thriller': 'mystery',
    'Science Fiction & Fantasy': 'science_fiction',
    'Self-Help': 'self-help',
    'Biography & Memoir': 'biography',
    'Young Adult': 'young_adult',
    "Children's Books": 'juvenile',
    'Literary Fiction': 'literary',
  };
  const subject = subjectMap[genre] || genre.toLowerCase().replace(/ & /g, '_').replace(/ /g, '_');
  const data = (await fetchJsonWithTimeout(
    `https://openlibrary.org/subjects/${encodeURIComponent(subject)}.json?limit=${limit}`
  )) as { works?: Array<{ title?: string; key?: string; authors?: Array<{ name?: string }> }> };
  return (data.works || [])
    .filter((w) => w.title?.trim())
    .map((w) => ({
      title: String(w.title).trim(),
      authors: (w.authors || []).slice(0, 2).map((a) => a.name || '').filter(Boolean).join(', '),
      source: 'open_library',
      genre,
      url: w.key ? `https://openlibrary.org${w.key}` : '',
    }));
}

export async function fetchGoogleBooks(genre: string, order: 'newest' | 'relevance' = 'relevance') {
  const params = new URLSearchParams({
    q: genre ? `subject:${genre}` : 'ebook',
    printType: 'books',
    langRestrict: 'en',
    maxResults: '8',
    orderBy: order,
  });
  const key = process.env.GOOGLE_BOOKS_API_KEY?.trim();
  if (key) params.set('key', key);
  const data = (await fetchJsonWithTimeout(
    `https://www.googleapis.com/books/v1/volumes?${params.toString()}`
  )) as {
    items?: Array<{ volumeInfo?: { title?: string; authors?: string[]; infoLink?: string } }>;
  };
  return (data.items || [])
    .map((it) => it.volumeInfo)
    .filter((info): info is NonNullable<typeof info> => Boolean(info?.title?.trim()))
    .map((info) => ({
      title: String(info.title).trim(),
      authors: (info.authors || []).join(', '),
      source: 'google_books',
      genre,
      url: info.infoLink || '',
    }));
}

export async function runLLMMarketBrief(
  n = 4,
  preferred: 'auto' | 'gemini' | 'template' = 'auto'
): Promise<NicheCandidate[]> {
  if (preferred === 'template' || configuredRemoteBackends().length === 0) return [];
  try {
    const system =
      'You are an ebook market analyst for indie KDP authors. Reply with ONLY a valid JSON array of objects, no markdown fences, no commentary. Each object: genre (string), name (niche name), demand_score (number 0-10), competition (low|medium|high|very high), originality (low|medium|high|very high), rationale (one sentence).';
    const user = `Propose ${n} commercially plausible, underserved ebook niches for English-language Kindle. Prefer coastal, small-town, practical non-fiction, or distinctive literary angles. Avoid overused billionaire romance and generic self-help.`;
    const reply = await callLLMWithFallback(system, user, {
      maxTokens: 900,
      temperature: 0.7,
      preferred,
    });
    const match = reply.text.match(/\[[\s\S]*\]/);
    if (!match) return [];
    const parsed = JSON.parse(match[0]) as Array<Record<string, unknown>>;
    return parsed
      .filter((r) => typeof r?.name === 'string' && r.name.trim())
      .map((r) => {
        const g = String(r.genre || 'Fiction').trim();
        const validGenre = (GENRES as readonly string[]).includes(g) ? g : 'Fiction';
        const [low, high] = genreBand(validGenre);
        return {
          name: String(r.name).trim(),
          genre: validGenre,
          demand_score: Number(r.demand_score) || 8.0,
          competition: String(r.competition || 'medium'),
          originality: String(r.originality || 'high'),
          rationale: String(r.rationale || 'LLM market brief'),
          source: 'llm_brief' as const,
          length_band: { low, high, target: Math.floor((low + high) / 2) },
        };
      });
  } catch {
    return [];
  }
}

export async function runMarketResearch(options: {
  liveResearch: boolean;
  targetGenre?: string;
  bible?: BookBible;
  count?: number;
  preferredBackend?: 'auto' | 'gemini' | 'template';
}): Promise<MarketResearchResult> {
  const { liveResearch, targetGenre, bible, count = 3, preferredBackend = 'auto' } = options;
  const sources: Record<string, string> = {};
  const openLibrary: MarketResearchResult['open_library'] = [];
  const googleBooks: MarketResearchResult['google_books'] = [];

  if (liveResearch) {
    const olGenres = targetGenre
      ? [targetGenre]
      : ['Mystery & Thriller', 'Romance', 'Science Fiction & Fantasy'];
    await Promise.all(
      olGenres.map(async (g) => {
        try {
          const rows = await fetchOpenLibrary(g, 8);
          openLibrary.push(...rows);
          sources[`open_library_${g}`] = `${rows.length} titles`;
        } catch (err) {
          sources[`open_library_${g}`] = `skipped: ${err instanceof Error ? err.message : 'error'}`;
        }
      })
    );

    const gbGenres = targetGenre ? [targetGenre] : ['Fiction', 'Mystery & Thriller'];
    const order = new Date().getUTCDate() % 2 === 0 ? 'newest' : 'relevance';
    for (const g of gbGenres) {
      try {
        const rows = await fetchGoogleBooks(g, order);
        googleBooks.push(...rows);
        sources[`google_${g}`] = `${rows.length} titles`;
      } catch (err) {
        sources[`google_${g}`] = `skipped: ${err instanceof Error ? err.message : 'error'}`;
        break;
      }
    }
  } else {
    sources.live_apis = 'disabled by research effort dial (offline curated pool)';
  }

  const llmBrief =
    preferredBackend !== 'template' && liveResearch
      ? await runLLMMarketBrief(4, preferredBackend)
      : [];
  sources.llm_brief =
    preferredBackend === 'template'
      ? 'skipped (template mode)'
      : llmBrief.length
        ? `${llmBrief.length} niches`
        : 'unavailable';

  const liveTitles = openLibrary.length + googleBooks.length;
  const mode =
    liveTitles === 0 && llmBrief.length === 0
      ? 'curated_rotation'
      : liveTitles === 0
        ? 'llm_assisted'
        : 'live_plus_rotation';
  const note =
    mode === 'curated_rotation'
      ? 'Niches come from the curated rotating pool (unique across runs).'
      : mode === 'llm_assisted'
        ? 'Live catalogues thin; niches informed by AI market brief + rotation.'
        : `Observed ${liveTitles} catalogue titles; niches blend live signals + rotation.`;

  const used = new Set(
    (bible?.books || [])
      .flatMap((b) => [b.title?.toLowerCase(), b.niche?.toLowerCase()])
      .filter((v): v is string => Boolean(v))
  );

  const seed = rotationSeed(bible);
  const genrePool = targetGenre ? [targetGenre] : Object.keys(NICHES);
  const candidates: NicheCandidate[] = [];

  for (const g of genrePool) {
    for (const [name, demand, comp, orig] of NICHES[g] || []) {
      const [low, high] = genreBand(g);
      candidates.push({
        name,
        genre: g,
        demand_score: demand,
        competition: comp,
        originality: orig,
        rationale: '',
        source: 'curated',
        length_band: { low, high, target: Math.floor((low + high) / 2) },
      });
    }
  }

  for (const row of llmBrief) {
    if (!targetGenre || row.genre === targetGenre) {
      candidates.push(row);
    }
  }

  const origRank: Record<string, number> = { 'very high': 4, high: 3, medium: 2, low: 1 };
  const fresh = candidates.filter((c) => !used.has(c.name.toLowerCase()));
  const pool = seededShuffle(fresh.length ? fresh : candidates, seed).sort((a, b) => {
    const aUsed = used.has(a.name.toLowerCase()) ? 0 : 1;
    const bUsed = used.has(b.name.toLowerCase()) ? 0 : 1;
    if (aUsed !== bUsed) return bUsed - aUsed;
    const ao = origRank[a.originality] || 2;
    const bo = origRank[b.originality] || 2;
    if (ao !== bo) return bo - ao;
    return b.demand_score - a.demand_score;
  });

  const refs = [...openLibrary, ...googleBooks].slice(0, 3).map((r) => r.title);
  const picked: NicheCandidate[] = [];
  const seenGenres = new Set<string>();
  for (const c of pool) {
    if (picked.length >= count) break;
    if (!targetGenre && seenGenres.has(c.genre) && picked.length < count - 1) continue;
    seenGenres.add(c.genre);
    picked.push({
      ...c,
      rationale:
        c.rationale ||
        `Selected from ${c.genre} pool (rotation seed ${seed}). Originality ${c.originality}, competition ${c.competition}. ${
          used.has(c.name.toLowerCase()) ? 'Reused — pool exhausted.' : 'Fresh (not previously used).'
        }`,
      evidence: [
        `Observed ${openLibrary.length} Open Library, ${googleBooks.length} Google Books; ${llmBrief.length} AI brief niches.`,
      ],
      reference_signals: refs,
    });
  }

  const lines = [
    '# Market research report',
    '',
    `Mode: **${mode}**`,
    '',
    note,
    '',
    '## Source status',
    ...Object.entries(sources).map(([k, v]) => `- ${k}: ${v}`),
    '',
    '## Selected niches',
    ...picked.map(
      (n) =>
        `- **${n.genre}** — ${n.name} (demand ${n.demand_score}, competition ${n.competition}, originality ${n.originality}, source ${n.source})`
    ),
  ];

  return {
    open_library: openLibrary,
    google_books: googleBooks,
    llm_brief: llmBrief,
    status: { mode, note, live_titles: liveTitles, sources },
    niches: picked,
    report_markdown: lines.join('\n') + '\n',
  };
}
