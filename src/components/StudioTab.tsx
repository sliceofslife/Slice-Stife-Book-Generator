import { BookOpen, Compass, Loader2, Play, RotateCcw, Save, Sparkles } from 'lucide-react';
import { useMemo } from 'react';
import { GENRES, RECOMMENDED, SCALE_LABELS } from '../../shared/catalogs';
import { estimateMinutes, resolveEffort } from '../../shared/effort';
import type {
  EffortSettings,
  GeneratedBook,
  GenerationJob,
  MarketResearchResult,
} from '../../shared/types';

interface StudioTabProps {
  settings: EffortSettings;
  onChangeSettings: (next: EffortSettings) => void;
  onApplyEffort: () => void;
  genreMode: 'auto' | 'pick';
  onChangeGenreMode: (mode: 'auto' | 'pick') => void;
  selectedGenre: string;
  onChangeGenre: (genre: string) => void;
  focus: string;
  onChangeFocus: (focus: string) => void;
  configuredRemote: string[];
  activeJob: GenerationJob | null;
  onGenerate: () => void;
  onPreviewResearch: () => void;
  researchLoading: boolean;
  researchPreview: MarketResearchResult | null;
  activeBook: GeneratedBook | null;
  logs: string[];
  onSwitchTab: (tab: 'studio' | 'illustrations' | 'bible' | 'diagnostics' | 'export') => void;
}

const DIALS: Array<{
  key: 'effort_length' | 'effort_detail' | 'effort_polish' | 'effort_research';
  label: string;
  hint: string;
}> = [
  { key: 'effort_length', label: 'Length', hint: 'Genre-aware word count target' },
  { key: 'effort_detail', label: 'Detail / expansion', hint: 'Expansion passes per chapter' },
  { key: 'effort_polish', label: 'Polish + continuity', hint: '95% length-gated line polish' },
  { key: 'effort_research', label: 'Research depth', hint: 'Live Open Library + Google Books' },
];

export function StudioTab({
  settings,
  onChangeSettings,
  onApplyEffort,
  genreMode,
  onChangeGenreMode,
  selectedGenre,
  onChangeGenre,
  focus,
  onChangeFocus,
  configuredRemote,
  activeJob,
  onGenerate,
  onPreviewResearch,
  researchLoading,
  researchPreview,
  activeBook,
  logs,
  onSwitchTab,
}: StudioTabProps) {
  const isRunning = activeJob?.status === 'running';

  const { resolved, estimate } = useMemo(() => {
    const r = resolveEffort(
      settings.effort_length,
      settings.effort_detail,
      settings.effort_polish,
      settings.effort_research,
      genreMode === 'pick' ? selectedGenre : undefined,
      settings.segment_words
    );
    const est = estimateMinutes(r, settings, configuredRemote);
    return { resolved: r, estimate: est };
  }, [settings, genreMode, selectedGenre, configuredRemote]);

  const handleResetRecommended = () => {
    onChangeSettings({
      ...settings,
      effort_length: RECOMMENDED.effort_length,
      effort_detail: RECOMMENDED.effort_detail,
      effort_polish: RECOMMENDED.effort_polish,
      effort_research: RECOMMENDED.effort_research,
    });
  };

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Left column: Controls */}
      <div className="space-y-5 lg:col-span-7">
        {/* What to write */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="font-serif-editorial text-lg font-semibold text-[#1f1b16]">
              What to write
            </h2>
            <button
              onClick={onPreviewResearch}
              disabled={researchLoading || isRunning}
              className="inline-flex items-center gap-1.5 rounded border border-[#d6cec0] bg-[#f7f4ee] px-3 py-1.5 text-xs font-medium text-[#3d352c] hover:bg-[#eee8dc] disabled:opacity-50"
            >
              {researchLoading ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Compass className="h-3.5 w-3.5" />
              )}
              Preview Market Niches
            </button>
          </div>

          <div className="space-y-3 text-sm">
            <label className="flex cursor-pointer items-center gap-2.5">
              <input
                type="radio"
                name="genreMode"
                checked={genreMode === 'auto'}
                onChange={() => onChangeGenreMode('auto')}
                className="accent-[#6b4d2e]"
              />
              <span className="font-medium text-[#1f1b16]">
                Let research decide (full auto)
              </span>
            </label>

            <div className="flex flex-wrap items-center gap-2.5">
              <label className="flex cursor-pointer items-center gap-2.5">
                <input
                  type="radio"
                  name="genreMode"
                  checked={genreMode === 'pick'}
                  onChange={() => onChangeGenreMode('pick')}
                  className="accent-[#6b4d2e]"
                />
                <span className="font-medium text-[#1f1b16]">Choose genre:</span>
              </label>
              <select
                value={selectedGenre}
                onChange={(e) => onChangeGenre(e.target.value)}
                disabled={genreMode !== 'pick'}
                className="rounded border border-[#d6cec0] bg-[#fcfaf6] px-2.5 py-1.5 text-sm text-[#1f1b16] disabled:opacity-50"
              >
                {GENRES.map((g) => (
                  <option key={g} value={g}>
                    {g}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-[#5c5346]">
                Optional focus (one line)
              </label>
              <input
                type="text"
                value={focus}
                onChange={(e) => onChangeFocus(e.target.value)}
                placeholder="e.g., winter ferry schedule, retired lighthouse keeper, 30-minute skillet meals"
                className="w-full rounded border border-[#d6cec0] bg-[#fcfaf6] px-3 py-2 text-sm text-[#1f1b16] placeholder:text-[#9a9082] focus:border-[#6b4d2e] focus:outline-none"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#efe9dd] pt-3 text-xs text-[#6c6255]">
              <span>
                {genreMode === 'auto'
                  ? 'Will pick genre and niche from current market research.'
                  : `Will research niches inside ${selectedGenre} only.`}
              </span>
              <div className="flex items-center gap-2">
                <span className="text-[#5c5346]">Engine:</span>
                <select
                  value={settings.llm_backend}
                  onChange={(e) =>
                    onChangeSettings({
                      ...settings,
                      llm_backend: e.target.value as EffortSettings['llm_backend'],
                    })
                  }
                  className="rounded border border-[#d6cec0] bg-[#fcfaf6] px-2 py-1 text-xs font-medium text-[#1f1b16]"
                >
                  <option value="auto">Auto (server AI → template fallback)</option>
                  <option value="gemini">Gemini (server-side)</option>
                  <option value="template">Template only (instant offline)</option>
                </select>
              </div>
            </div>
          </div>

          {researchPreview && (
            <div className="mt-4 rounded-md border border-[#e2dacb] bg-[#f9f6f0] p-3.5 text-xs">
              <div className="mb-2 flex items-center justify-between font-medium text-[#3d352c]">
                <span>Market Research Snapshot ({researchPreview.status.mode})</span>
                <span className="text-[#6c6255]">
                  {researchPreview.status.live_titles} live titles
                </span>
              </div>
              <div className="space-y-1.5">
                {researchPreview.niches.map((n, i) => (
                  <div
                    key={`${n.genre}-${n.name}-${i}`}
                    className="flex flex-wrap items-baseline justify-between gap-2 border-t border-[#ebe4d7] pt-1.5 first:border-0 first:pt-0"
                  >
                    <div>
                      <span className="font-semibold text-[#1f1b16]">{n.name}</span>{' '}
                      <span className="text-[#6c6255]">({n.genre})</span>
                    </div>
                    <span className="text-[11px] text-[#5c5346]">
                      Demand {n.demand_score} · Comp: {n.competition} · Orig: {n.originality}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>

        {/* Effort & Time */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-serif-editorial text-lg font-semibold text-[#1f1b16]">
                Effort &amp; Time
              </h2>
              <p className="text-xs text-[#6c6255]">
                Sliding scales (Minimal → Maximum) control length, passes, polish, and research depth
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={handleResetRecommended}
                className="inline-flex items-center gap-1 rounded border border-[#d6cec0] bg-[#f7f4ee] px-2.5 py-1.5 text-xs font-medium text-[#3d352c] hover:bg-[#eee8dc]"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Recommended
              </button>
              <button
                onClick={onApplyEffort}
                className="inline-flex items-center gap-1 rounded border border-[#6b4d2e] bg-white px-2.5 py-1.5 text-xs font-medium text-[#6b4d2e] hover:bg-[#f7f2eb]"
              >
                <Save className="h-3.5 w-3.5" />
                Apply Effort
              </button>
            </div>
          </div>

          <div className="space-y-4">
            {DIALS.map(({ key, label, hint }) => {
              const val = settings[key];
              return (
                <div key={key} className="space-y-1">
                  <div className="flex items-center justify-between text-sm">
                    <div>
                      <span className="font-medium text-[#1f1b16]">{label}</span>
                      <span className="ml-2 text-xs text-[#7a6f61]">{hint}</span>
                    </div>
                    <span className="text-xs font-semibold text-[#6b4d2e]">
                      {SCALE_LABELS[val]}
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="w-12 text-[11px] text-[#7a6f61]">{SCALE_LABELS[0]}</span>
                    <input
                      type="range"
                      min={0}
                      max={4}
                      step={1}
                      value={val}
                      onChange={(e) =>
                        onChangeSettings({
                          ...settings,
                          [key]: Number(e.target.value),
                        })
                      }
                      className="h-1.5 flex-1 cursor-pointer appearance-none rounded bg-[#e6dfd2] accent-[#6b4d2e]"
                    />
                    <span className="w-14 text-right text-[11px] text-[#7a6f61]">
                      {SCALE_LABELS[4]}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-4 rounded-md border border-[#e3dacb] bg-[#f8f5ee] px-3.5 py-2.5 text-xs font-medium text-[#3d352c]">
            <div>Estimate: {estimate.summary}</div>
            <div className="mt-1 flex flex-wrap gap-x-4 gap-y-0.5 text-[11px] font-normal text-[#6c6255]">
              <span>Detail: {resolved.labels.detail}</span>
              <span>Polish: {resolved.labels.polish}</span>
              <span>Research: {resolved.labels.research}</span>
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-3">
            <button
              onClick={onGenerate}
              disabled={isRunning}
              className="inline-flex items-center gap-2 rounded-md bg-[#2b241c] px-5 py-2.5 text-sm font-medium text-[#fcfaf6] shadow-sm transition hover:bg-[#3f3529] disabled:opacity-60"
            >
              {isRunning ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Play className="h-4 w-4 fill-current" />
              )}
              {isRunning ? 'Generating Book…' : 'Generate One Book'}
            </button>
            <span className="text-xs text-[#6c6255]">
              Research runs automatically before drafting.
            </span>
          </div>
        </section>

        {/* Progress Bar */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-4">
          <div className="mb-1.5 flex items-center justify-between text-xs">
            <span className="font-medium text-[#3d352c]">
              {activeJob ? activeJob.stage : 'Ready to generate'}
            </span>
            <span className="font-semibold text-[#6b4d2e]">
              {activeJob ? `${activeJob.progress}%` : '0%'}
            </span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#ebe5d8]">
            <div
              className={`h-full transition-all duration-300 ${
                activeJob?.status === 'failed'
                  ? 'bg-[#9b3a3a]'
                  : activeJob?.status === 'completed_with_deficiencies'
                    ? 'bg-[#b7791f]'
                    : 'bg-[#6b4d2e]'
              }`}
              style={{ width: `${activeJob?.progress ?? 0}%` }}
            />
          </div>
          {activeJob && (
            <div className="mt-1.5 flex items-center justify-between text-[11px] text-[#6c6255]">
              <span>
                Chapters saved: {activeJob.chapters_done}/{activeJob.chapters_total}
              </span>
              <span>
                Elapsed: {Math.floor(activeJob.elapsed_seconds / 60)}m{' '}
                {activeJob.elapsed_seconds % 60}s
              </span>
            </div>
          )}
        </section>
      </div>

      {/* Right column: Active book result & log */}
      <div className="space-y-5 lg:col-span-5">
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-serif-editorial text-lg font-semibold text-[#1f1b16]">
              <BookOpen className="h-4.5 w-4.5 text-[#6b4d2e]" />
              Current Manuscript
            </h2>
            {activeBook && (
              <span
                className={`rounded px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${
                  activeBook.spec.generation_status === 'complete'
                    ? 'bg-[#e6f2ea] text-[#1f5c35]'
                    : 'bg-[#fdf2d8] text-[#8a5b0c]'
                }`}
              >
                {activeBook.spec.generation_status === 'complete' ? 'Complete' : 'Deficiencies'}
              </span>
            )}
          </div>

          {activeBook ? (
            <div className="space-y-3 text-sm">
              <div>
                <h3 className="font-serif-editorial text-xl font-bold text-[#1f1b16]">
                  {activeBook.spec.title}
                </h3>
                <p className="text-xs text-[#6c6255]">
                  {activeBook.spec.genre} · {activeBook.spec.niche}
                </p>
              </div>

              <div className="grid grid-cols-3 gap-2 rounded-md border border-[#ebe4d7] bg-[#f9f6f0] p-2.5 text-center">
                <div>
                  <div className="text-base font-semibold text-[#1f1b16]">
                    {activeBook.spec.word_count.toLocaleString()}
                  </div>
                  <div className="text-[10px] uppercase tracking-wide text-[#6c6255]">Words</div>
                </div>
                <div>
                  <div className="text-base font-semibold text-[#1f1b16]">
                    {activeBook.chapters.length}
                  </div>
                  <div className="text-[10px] uppercase tracking-wide text-[#6c6255]">Chapters</div>
                </div>
                <div>
                  <div
                    className={`text-base font-semibold ${
                      activeBook.qc.passed ? 'text-[#1f5c35]' : 'text-[#8a5b0c]'
                    }`}
                  >
                    {activeBook.qc.passed ? 'PASS' : `${activeBook.qc.issues.length} Issues`}
                  </div>
                  <div className="text-[10px] uppercase tracking-wide text-[#6c6255]">QC Check</div>
                </div>
              </div>

              {activeBook.spec.premise && (
                <p className="text-xs italic leading-relaxed text-[#4f463b]">
                  {activeBook.spec.premise}
                </p>
              )}

              <div className="max-h-52 overflow-y-auto rounded-md border border-[#e7e0d2] bg-[#fcfaf6] p-3 font-serif-editorial text-xs leading-relaxed text-[#2c261f]">
                <div className="mb-1.5 font-sans text-[10px] font-semibold uppercase tracking-wider text-[#7a6f61]">
                  Chapter 1 Preview — {activeBook.chapters[0]?.title}
                </div>
                {activeBook.chapters[0]?.body.split(/\n{2,}/).slice(0, 3).map((para, idx) => (
                  <p key={idx} className="mb-2 last:mb-0">
                    {para}
                  </p>
                ))}
              </div>

              <div className="flex flex-wrap gap-2 pt-1">
                <button
                  onClick={() => onSwitchTab('illustrations')}
                  className="inline-flex items-center gap-1 rounded border border-[#d6cec0] bg-[#f7f4ee] px-2.5 py-1.5 text-xs font-medium text-[#3d352c] hover:bg-[#eee8dc]"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  Illustration Studio
                </button>
                <button
                  onClick={() => onSwitchTab('diagnostics')}
                  className="rounded border border-[#d6cec0] bg-[#f7f4ee] px-2.5 py-1.5 text-xs font-medium text-[#3d352c] hover:bg-[#eee8dc]"
                >
                  QC &amp; Black Box
                </button>
                <button
                  onClick={() => onSwitchTab('export')}
                  className="rounded border border-[#6b4d2e] bg-[#6b4d2e] px-2.5 py-1.5 text-xs font-medium text-white hover:bg-[#573e24]"
                >
                  Export / KDP Pack
                </button>
              </div>
            </div>
          ) : (
            <div className="rounded-md border border-dashed border-[#d6cec0] bg-[#fcfaf6] px-4 py-10 text-center text-sm text-[#6c6255]">
              No manuscript generated yet. Configure your genre and effort dials, then click{' '}
              <strong className="text-[#3d352c]">Generate One Book</strong>.
            </div>
          )}
        </section>

        {/* Production Log */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-4">
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#6c6255]">
            Production Log
          </h3>
          <div className="h-56 overflow-y-auto rounded border border-[#e7e0d2] bg-[#1f1b16] p-3 font-mono text-[11px] leading-relaxed text-[#e6dfd2]">
            {logs.map((line, i) => (
              <div key={i} className="whitespace-pre-wrap break-words">
                {line}
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
