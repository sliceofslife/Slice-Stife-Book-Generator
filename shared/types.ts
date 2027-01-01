export interface CharacterSpec {
  name: string;
  role: string;
  trait?: string;
}

export interface BookSpec {
  id: string;
  title: string;
  genre: string;
  niche: string;
  premise?: string;
  originality_hook?: string;
  tropes?: string[];
  narrator: string;
  structure: string;
  visual_style?: string;
  characters: CharacterSpec[];
  reference_signals?: string[];
  chapter_summaries?: string[];
  word_count: number;
  target_words: number;
  chapters_count: number;
  generation_status: 'complete' | 'completed_with_deficiencies' | 'draft';
  generation_problems: string[];
  backend_used: string;
  created_at: string;
  status?: string;
}

export interface NicheCandidate {
  name: string;
  genre: string;
  demand_score: number;
  competition: string;
  originality: string;
  rationale: string;
  source: 'curated' | 'llm_brief';
  evidence?: string[];
  reference_signals?: string[];
  length_band?: { low: number; high: number; target: number };
}

export interface MarketResearchResult {
  open_library: Array<{ title: string; authors: string; source: string; genre: string; url: string }>;
  google_books: Array<{ title: string; authors: string; source: string; genre: string; url: string }>;
  llm_brief: NicheCandidate[];
  status: {
    mode: string;
    note: string;
    live_titles: number;
    sources: Record<string, string>;
  };
  niches: NicheCandidate[];
  report_markdown: string;
}

export interface EffortSettings {
  effort_length: number;
  effort_detail: number;
  effort_polish: number;
  effort_research: number;
  segment_words: number;
  pacing: 'auto' | 'fixed';
  otpm_wait_seconds: number;
  illustration_scope: number;
  illustration_style: number;
  image_backend: 'local' | 'pollinations';
  llm_backend: 'auto' | 'gemini' | 'template';
  words_per_book_min: number;
  words_per_book_max: number;
  chapters_per_book: number;
  chapter_target_words: number;
  chapter_max_tokens: number;
  expand_passes: number;
  expand_chapters: boolean;
  do_polish: boolean;
  do_continuity: boolean;
  live_research: boolean;
  qc_floor: number;
  target_words: number;
}

export interface EffortResolved {
  length_level: number;
  detail_level: number;
  polish_level: number;
  research_level: number;
  genre: string;
  band_low: number;
  band_high: number;
  words_per_chapter: number;
  max_tokens: number;
  segments_per_chapter: number;
  expand_passes: number;
  expand_chapters: boolean;
  polish: boolean;
  continuity: boolean;
  live_research: boolean;
  chapters: number;
  target_words: number;
  qc_floor: number;
  estimated_calls: number;
  labels: {
    length: string;
    detail: string;
    polish: string;
    research: string;
  };
}

export interface EffortEstimate {
  backends: string[];
  minutes_low: number;
  minutes_high: number;
  minutes: number;
  calls: number;
  target_words: number;
  qc_floor: number;
  apis_suggested: number;
  apis_configured: number;
  apis_hint: string;
  summary: string;
}

export interface QCResult {
  word_count: number;
  issues: string[];
  passed: boolean;
  metrics: {
    chapters_detected: number;
    truncated_chapters: number;
    filler_hits: number;
    ai_phrase_hits: number;
    avg_sentence_words: number;
    sentence_spread: number;
  };
}

export interface BlackBoxEvent {
  time: string;
  run: string;
  event: string;
  [key: string]: unknown;
}

export interface BlackBoxMetricRow {
  time: string;
  chapter: number | string;
  stage: string;
  backend: string;
  model: string;
  seconds: number;
  prompt_tokens: number | string;
  completion_tokens: number | string;
  finish_reason: string;
  target_words: number;
  words_before: number;
  words_after: number;
  net_change: number;
  accepted: boolean;
  truncated: boolean;
  ends_cleanly: boolean;
  note: string;
}

export interface BlackBoxRevision {
  time: string;
  run: string;
  chapter: number;
  stage: string;
  words_before: number;
  words_after: number;
  net_change: number;
  accepted: boolean;
  note: string;
}

export interface BookDiagnostics {
  run_id: string;
  events: BlackBoxEvent[];
  metrics: BlackBoxMetricRow[];
  revisions: BlackBoxRevision[];
  errors: string[];
  generation_report_md: string;
  quality_report_md: string;
  elapsed_seconds: number;
  wait_seconds: number;
  calls: number;
  failed_calls: number;
}

export interface ChapterArtAsset {
  index: number;
  label: string;
  prompt: string;
  svg: string;
  imageUrl?: string;
}

export interface ArtBrief {
  title: string;
  genre: string;
  niche: string;
  premise: string;
  originality_hook: string;
  visual_style: string;
  key_moments: string[];
  cover_prompt: string;
  chapter_prompts: string[];
  palette: [number, number, number][];
}

export interface BookIllustrations {
  scope: 'cover_only' | 'cover_chapters' | 'full_print';
  style: 'clean' | 'atmospheric' | 'bold';
  backend: 'local' | 'pollinations';
  brief: ArtBrief;
  coverSvg: string;
  coverImageUrl?: string;
  chapters: ChapterArtAsset[];
  printPersonality?: string;
}

export interface PublishPack {
  title: string;
  author: string;
  genre: string;
  niche: string;
  blurb: string;
  keywords: string[];
  bisac: string[];
  cover_brief: string;
  checklist_md: string;
  word_count: number;
  narrator: string;
}

export interface GeneratedChapter {
  number: number;
  title: string;
  body: string;
  summary: string;
  word_count: number;
  ends_cleanly: boolean;
}

export interface GeneratedBook {
  spec: BookSpec;
  chapters: GeneratedChapter[];
  manuscript: string;
  qc: QCResult;
  research: MarketResearchResult;
  diagnostics: BookDiagnostics;
  publish_pack: PublishPack;
  illustrations?: BookIllustrations;
}

export interface BookBible {
  books: Array<BookSpec & { added_at?: string }>;
  used_concepts: string[];
  used_titles: string[];
  used_premises: string[];
  used_tropes: string[];
  series: string[];
  characters: Record<string, { role: string; traits: string[]; first_seen: string; notes: string }>;
  places: Record<string, { description: string; first_seen: string }>;
  open_threads: Array<{ text: string; opened_in: string; status: 'open' | 'closed' }>;
  forbidden_beats: string[];
}

export interface ProviderStatus {
  id: string;
  name: string;
  backend: string;
  free: boolean;
  configured: boolean;
  env_var: string;
  signup_url: string;
  docs_url: string;
  model_default: string;
  notes: string;
  steps: string[];
}

export interface GenerationJob {
  id: string;
  status: 'running' | 'completed' | 'completed_with_deficiencies' | 'failed';
  stage: string;
  progress: number;
  chapters_done: number;
  chapters_total: number;
  started_at: number;
  elapsed_seconds: number;
  logs: string[];
  error?: string;
  book?: GeneratedBook;
}
