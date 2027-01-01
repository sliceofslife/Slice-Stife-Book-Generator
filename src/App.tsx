import {
  Activity,
  BookMarked,
  BookText,
  Download,
  Palette,
  Server,
  Sparkles,
} from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { PRIVACY_NOTICE } from '../shared/catalogs';
import { applyEffortToSettings, resolveEffort } from '../shared/effort';
import type {
  BookBible,
  BookIllustrations,
  EffortSettings,
  GeneratedBook,
  GenerationJob,
  MarketResearchResult,
  ProviderStatus,
  QCResult,
} from '../shared/types';
import { BibleTab } from './components/BibleTab';
import { DiagnosticsTab } from './components/DiagnosticsTab';
import { ExportTab } from './components/ExportTab';
import { IllustrationTab } from './components/IllustrationTab';
import { ProvidersModal } from './components/ProvidersModal';
import { StudioTab } from './components/StudioTab';
import {
  addBookToBible,
  downloadBlob,
  emptyBible,
  loadBible,
  loadBooks,
  loadSettings,
  saveBible,
  saveBooks,
  saveSettings,
} from './lib/storage';

type TabId = 'studio' | 'illustrations' | 'bible' | 'diagnostics' | 'export';

const TABS: Array<{ id: TabId; label: string; icon: typeof BookText }> = [
  { id: 'studio', label: 'Studio', icon: Sparkles },
  { id: 'illustrations', label: 'Illustration Studio', icon: Palette },
  { id: 'bible', label: 'Book Bible', icon: BookMarked },
  { id: 'diagnostics', label: 'QC & Diagnostics', icon: Activity },
  { id: 'export', label: 'Export & KDP', icon: Download },
];

export default function App() {
  const [tab, setTab] = useState<TabId>('studio');
  const [settings, setSettings] = useState<EffortSettings>(() => loadSettings());
  const [bible, setBible] = useState<BookBible>(() => loadBible());
  const [books, setBooks] = useState<GeneratedBook[]>(() => loadBooks());
  const [activeBookId, setActiveBookId] = useState<string | null>(() => loadBooks()[0]?.spec.id ?? null);

  const [genreMode, setGenreMode] = useState<'auto' | 'pick'>('auto');
  const [selectedGenre, setSelectedGenre] = useState('Mystery & Thriller');
  const [focus, setFocus] = useState('');

  const [providers, setProviders] = useState<ProviderStatus[]>([]);
  const [configuredRemote, setConfiguredRemote] = useState<string[]>([]);
  const [providersOpen, setProvidersOpen] = useState(false);

  const [researchLoading, setResearchLoading] = useState(false);
  const [researchPreview, setResearchPreview] = useState<MarketResearchResult | null>(null);

  const [activeJob, setActiveJob] = useState<GenerationJob | null>(null);
  const [logs, setLogs] = useState<string[]>([PRIVACY_NOTICE]);
  const [illusLoading, setIllusLoading] = useState(false);
  const [qcBusy, setQcBusy] = useState(false);
  const [exporting, setExporting] = useState<string | null>(null);

  const pollTimerRef = useRef<number | null>(null);
  const activeBook = books.find((b) => b.spec.id === activeBookId) ?? books[0] ?? null;

  const appendLog = useCallback((msg: string) => {
    const stamp = new Date().toTimeString().slice(0, 8);
    setLogs((prev) => [...prev.slice(-199), `[${stamp}] ${msg}`]);
  }, []);

  useEffect(() => {
    saveSettings(settings);
  }, [settings]);

  useEffect(() => {
    saveBible(bible);
  }, [bible]);

  useEffect(() => {
    saveBooks(books);
  }, [books]);

  useEffect(() => {
    fetch('/api/providers')
      .then((r) => r.json())
      .then((data: { providers: ProviderStatus[]; configured_remote: string[] }) => {
        setProviders(data.providers || []);
        setConfiguredRemote(data.configured_remote || []);
        if ((data.configured_remote || []).length > 0) {
          appendLog(`Server AI chain: ${data.configured_remote.join(' -> ')}`);
        } else {
          appendLog('No server AI key detected — built-in Template mode is ready.');
        }
      })
      .catch(() => {
        appendLog('Could not read server provider status.');
      });
  }, [appendLog]);

  useEffect(() => {
    return () => {
      if (pollTimerRef.current) window.clearInterval(pollTimerRef.current);
    };
  }, []);

  const handleApplyEffort = () => {
    const resolved = resolveEffort(
      settings.effort_length,
      settings.effort_detail,
      settings.effort_polish,
      settings.effort_research,
      genreMode === 'pick' ? selectedGenre : undefined,
      settings.segment_words
    );
    const updated = applyEffortToSettings(settings, resolved);
    setSettings(updated);
    appendLog(`Effort saved: ${resolved.labels.length} · ${resolved.labels.detail} · ${resolved.labels.polish}`);
  };

  const handlePreviewResearch = async () => {
    setResearchLoading(true);
    try {
      const res = await fetch('/api/research', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          liveResearch: settings.effort_research >= 2,
          genre: genreMode === 'pick' ? selectedGenre : undefined,
          bible,
          preferredBackend: settings.llm_backend,
        }),
      });
      const data = (await res.json()) as MarketResearchResult & { error?: string };
      if (!res.ok) throw new Error(data.error || 'Research request failed');
      setResearchPreview(data);
      appendLog(
        `Market preview: mode=${data.status.mode} · ${data.status.live_titles} live titles · ${data.niches.length} niches`
      );
    } catch (err) {
      appendLog(`Research preview failed: ${err instanceof Error ? err.message : 'error'}`);
    } finally {
      setResearchLoading(false);
    }
  };

  const handleGenerate = async () => {
    if (activeJob?.status === 'running') return;
    const resolved = resolveEffort(
      settings.effort_length,
      settings.effort_detail,
      settings.effort_polish,
      settings.effort_research,
      genreMode === 'pick' ? selectedGenre : undefined,
      settings.segment_words
    );
    const updatedSettings = applyEffortToSettings(settings, resolved);
    setSettings(updatedSettings);

    try {
      const res = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          genreMode,
          selectedGenre,
          focus,
          settings: updatedSettings,
          bible,
        }),
      });
      const data = (await res.json()) as { jobId?: string; error?: string };
      if (!res.ok || !data.jobId) throw new Error(data.error || 'Failed to start generation');

      const jobId = data.jobId;
      appendLog(`Started generation job ${jobId}`);

      if (pollTimerRef.current) window.clearInterval(pollTimerRef.current);
      const poll = async () => {
        try {
          const jr = await fetch(`/api/jobs/${jobId}`);
          if (!jr.ok) return;
          const job = (await jr.json()) as GenerationJob;
          setActiveJob(job);
          if (job.logs.length > 0) {
            setLogs([PRIVACY_NOTICE, ...job.logs]);
          }
          if (job.status !== 'running') {
            if (pollTimerRef.current) {
              window.clearInterval(pollTimerRef.current);
              pollTimerRef.current = null;
            }
            if (job.book) {
              const finished = job.book;
              setBooks((prev) => [finished, ...prev.filter((b) => b.spec.id !== finished.spec.id)]);
              setActiveBookId(finished.spec.id);
              setBible((prev) => addBookToBible(prev, finished.spec));
              setResearchPreview(finished.research);
            }
          }
        } catch {
          // keep polling briefly
        }
      };

      void poll();
      pollTimerRef.current = window.setInterval(() => void poll(), 1200);
    } catch (err) {
      appendLog(`ERROR: ${err instanceof Error ? err.message : 'Generation failed'}`);
    }
  };

  const handleGenerateIllustrations = async () => {
    if (!activeBook) return;
    setIllusLoading(true);
    try {
      const res = await fetch('/api/illustrations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          book: activeBook,
          scope: settings.illustration_scope,
          style: settings.illustration_style,
          backend: settings.image_backend,
        }),
      });
      const data = (await res.json()) as BookIllustrations & { error?: string };
      if (!res.ok) throw new Error(data.error || 'Illustration generation failed');
      setBooks((prev) =>
        prev.map((b) =>
          b.spec.id === activeBook.spec.id ? { ...b, illustrations: data } : b
        )
      );
      appendLog(
        `Illustrations updated for "${activeBook.spec.title}" (${data.backend}, ${data.chapters.length} chapter openers).`
      );
    } catch (err) {
      appendLog(`Illustration error: ${err instanceof Error ? err.message : 'error'}`);
    } finally {
      setIllusLoading(false);
    }
  };

  const handleRerunQC = async () => {
    if (!activeBook) return;
    setQcBusy(true);
    try {
      const res = await fetch('/api/qc', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book: activeBook }),
      });
      const data = (await res.json()) as { qc: QCResult; report_md: string; error?: string };
      if (!res.ok) throw new Error(data.error || 'QC failed');
      setBooks((prev) =>
        prev.map((b) =>
          b.spec.id === activeBook.spec.id
            ? {
                ...b,
                qc: data.qc,
                diagnostics: { ...b.diagnostics, quality_report_md: data.report_md },
              }
            : b
        )
      );
      appendLog(
        `QC re-run for "${activeBook.spec.title}": ${data.qc.passed ? 'PASS' : `${data.qc.issues.length} issues`}`
      );
    } catch (err) {
      appendLog(`QC error: ${err instanceof Error ? err.message : 'error'}`);
    } finally {
      setQcBusy(false);
    }
  };

  const handleExportDiagnostics = async () => {
    if (!activeBook) return;
    try {
      const res = await fetch('/api/diagnostics/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book: activeBook }),
      });
      if (!res.ok) throw new Error('Diagnostic export failed');
      const blob = await res.blob();
      const slug = activeBook.spec.title.toLowerCase().replace(/[^a-z0-9_-]+/g, '_');
      downloadBlob(blob, `diagnostic_report_${slug}.md`);
      appendLog(`Exported diagnostic report for "${activeBook.spec.title}".`);
    } catch (err) {
      appendLog(`Diagnostic export error: ${err instanceof Error ? err.message : 'error'}`);
    }
  };

  const handleDownloadExport = async (format: 'epub' | 'docx' | 'md' | 'zip') => {
    if (!activeBook) return;
    setExporting(format);
    try {
      const res = await fetch(`/api/export/${format}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ book: activeBook }),
      });
      if (!res.ok) throw new Error(`Export ${format} failed`);
      const blob = await res.blob();
      const slug = activeBook.spec.title.toLowerCase().replace(/[^a-z0-9_-]+/g, '_');
      const ext = format === 'zip' ? '_publish_pack.zip' : `.${format}`;
      downloadBlob(blob, `${slug}${ext}`);
      appendLog(`Downloaded ${slug}${ext}`);
    } catch (err) {
      appendLog(`Export error: ${err instanceof Error ? err.message : 'error'}`);
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="min-h-screen bg-[#f7f4ee] text-[#1f1b16]">
      {/* Header */}
      <header className="border-b border-[#dfd7c8] bg-[#fcfaf6] no-print">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-[#2b241c] text-[#e8d8be]">
              <BookText className="h-5 w-5" />
            </div>
            <div>
              <h1 className="font-serif-editorial text-xl font-bold tracking-tight text-[#1f1b16]">
                Slife Strife Publishing Engine
              </h1>
              <p className="text-xs text-[#6c6255]">
                Market research · Segmented drafting · Black Box QC · Illustration · KDP Export
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {books.length > 1 && (
              <select
                value={activeBook?.spec.id || ''}
                onChange={(e) => setActiveBookId(e.target.value)}
                className="max-w-[220px] rounded border border-[#d6cec0] bg-white px-2.5 py-1.5 text-xs text-[#1f1b16]"
              >
                {books.map((b) => (
                  <option key={b.spec.id} value={b.spec.id}>
                    {b.spec.title}
                  </option>
                ))}
              </select>
            )}
            <button
              onClick={() => setProvidersOpen(true)}
              className="inline-flex items-center gap-1.5 rounded border border-[#d6cec0] bg-white px-3 py-1.5 text-xs font-medium text-[#3d352c] hover:bg-[#f2ece1]"
            >
              <Server className="h-3.5 w-3.5 text-[#6b4d2e]" />
              {configuredRemote.length > 0
                ? `Backend: ${configuredRemote[0]}`
                : 'Backend: Template'}
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-5">
          {TABS.map(({ id, label, icon: Icon }) => {
            const active = tab === id;
            return (
              <button
                key={id}
                onClick={() => setTab(id)}
                className={`inline-flex items-center gap-1.5 whitespace-nowrap border-b-2 px-3.5 py-2.5 text-xs font-medium transition ${
                  active
                    ? 'border-[#6b4d2e] text-[#1f1b16]'
                    : 'border-transparent text-[#6c6255] hover:border-[#d6cec0] hover:text-[#1f1b16]'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </button>
            );
          })}
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-5 py-6">
        {tab === 'studio' && (
          <StudioTab
            settings={settings}
            onChangeSettings={setSettings}
            onApplyEffort={handleApplyEffort}
            genreMode={genreMode}
            onChangeGenreMode={setGenreMode}
            selectedGenre={selectedGenre}
            onChangeGenre={setSelectedGenre}
            focus={focus}
            onChangeFocus={setFocus}
            configuredRemote={configuredRemote}
            activeJob={activeJob}
            onGenerate={() => void handleGenerate()}
            onPreviewResearch={() => void handlePreviewResearch()}
            researchLoading={researchLoading}
            researchPreview={researchPreview}
            activeBook={activeBook}
            logs={logs}
            onSwitchTab={setTab}
          />
        )}

        {tab === 'illustrations' && (
          <IllustrationTab
            book={activeBook}
            settings={settings}
            onChangeSettings={setSettings}
            onGenerateIllustrations={() => void handleGenerateIllustrations()}
            loading={illusLoading}
          />
        )}

        {tab === 'bible' && (
          <BibleTab
            bible={bible}
            onUpdateBible={setBible}
            onClearBible={() => {
              setBible(emptyBible());
              appendLog('Book Bible cleared.');
            }}
          />
        )}

        {tab === 'diagnostics' && (
          <DiagnosticsTab
            book={activeBook}
            onRerunQC={() => void handleRerunQC()}
            onExportDiagnostics={() => void handleExportDiagnostics()}
            busy={qcBusy}
          />
        )}

        {tab === 'export' && (
          <ExportTab
            book={activeBook}
            onDownloadExport={(fmt) => void handleDownloadExport(fmt)}
            exporting={exporting}
          />
        )}
      </main>

      <ProvidersModal
        open={providersOpen}
        onClose={() => setProvidersOpen(false)}
        providers={providers}
      />
    </div>
  );
}
