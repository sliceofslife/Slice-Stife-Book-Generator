import crypto from 'node:crypto';
import express from 'express';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer as createViteServer } from 'vite';
import { DEFAULT_SETTINGS, SCOPE_IDS, STYLE_IDS } from './shared/catalogs';
import { estimateMinutes, resolveEffort } from './shared/effort';
import { formatQCReportMarkdown, runQC } from './shared/qc';
import type { BookBible, EffortSettings, GeneratedBook, GenerationJob } from './shared/types';
import { exportDiagnosticBundle } from './server/blackbox';
import { buildDocxBuffer, buildEpubBuffer, buildPublishPackZip } from './server/exporters';
import { executeGenerationJob } from './server/generator';
import { configuredRemoteBackends, getProviderStatuses } from './server/llm';
import { runMarketResearch } from './server/market';
import { generateIllustrations } from './server/templates';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT || 3000);
const isProd = process.env.NODE_ENV === 'production';

// In-memory job and book cache (per web.md — ephemeral container storage)
const jobs = new Map<string, GenerationJob>();
const booksById = new Map<string, GeneratedBook>();

function safeSlug(title: string): string {
  return (title || 'book').toLowerCase().replace(/[^a-z0-9_-]+/g, '_').replace(/^_|_$/g, '') || 'book';
}

async function startServer() {
  const app = express();
  app.use(express.json({ limit: '15mb' }));

  app.get('/api/health', (_req, res) => {
    res.json({ ok: true, status: 'ready' });
  });

  app.get('/api/providers', (_req, res) => {
    res.json({
      providers: getProviderStatuses(),
      configured_remote: configuredRemoteBackends(),
    });
  });

  app.post('/api/effort/estimate', (req, res) => {
    const body = req.body as Partial<EffortSettings> & { genre?: string };
    const settings: EffortSettings = { ...DEFAULT_SETTINGS, ...body };
    const resolved = resolveEffort(
      settings.effort_length,
      settings.effort_detail,
      settings.effort_polish,
      settings.effort_research,
      body.genre,
      settings.segment_words
    );
    const estimate = estimateMinutes(resolved, settings, configuredRemoteBackends());
    res.json({ resolved, estimate });
  });

  app.post('/api/research', async (req, res) => {
    try {
      const { liveResearch = true, genre, bible, preferredBackend = 'auto' } = req.body as {
        liveResearch?: boolean;
        genre?: string;
        bible?: BookBible;
        preferredBackend?: 'auto' | 'gemini' | 'template';
      };
      const result = await runMarketResearch({
        liveResearch,
        targetGenre: genre || undefined,
        bible,
        count: 3,
        preferredBackend,
      });
      res.json(result);
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Research failed' });
    }
  });

  app.post('/api/generate', (req, res) => {
    const body = req.body as {
      genreMode?: 'auto' | 'pick';
      selectedGenre?: string;
      focus?: string;
      settings?: Partial<EffortSettings>;
      bible?: BookBible;
    };

    const jobId = `job_${Date.now()}_${crypto.randomBytes(3).toString('hex')}`;
    const job: GenerationJob = {
      id: jobId,
      status: 'running',
      stage: 'Initializing generation pipeline',
      progress: 2,
      chapters_done: 0,
      chapters_total: 12,
      started_at: Date.now(),
      elapsed_seconds: 0,
      logs: [`[${new Date().toTimeString().slice(0, 8)}] Starting market research...`],
    };
    jobs.set(jobId, job);

    const settings: EffortSettings = { ...DEFAULT_SETTINGS, ...(body.settings || {}) };
    void executeGenerationJob(
      job,
      {
        genreMode: body.genreMode === 'pick' ? 'pick' : 'auto',
        selectedGenre: body.selectedGenre,
        focus: body.focus,
        settings,
        bible: body.bible,
      },
      (book) => {
        booksById.set(book.spec.id, book);
      }
    );

    res.status(202).json({ jobId });
  });

  app.get('/api/jobs/:jobId', (req, res) => {
    const job = jobs.get(req.params.jobId);
    if (!job) {
      res.status(404).json({ error: 'Job not found' });
      return;
    }
    if (job.status === 'running') {
      job.elapsed_seconds = Math.round((Date.now() - job.started_at) / 1000);
    }
    res.json(job);
  });

  app.post('/api/illustrations', (req, res) => {
    const { book, scope = 0, style = 1, backend = 'local' } = req.body as {
      book?: GeneratedBook;
      scope?: number;
      style?: number;
      backend?: 'local' | 'pollinations';
    };
    if (!book?.spec) {
      res.status(400).json({ error: 'Book data required' });
      return;
    }
    const scopeId = SCOPE_IDS[Math.max(0, Math.min(2, Number(scope) || 0))] || 'cover_only';
    const styleId = STYLE_IDS[Math.max(0, Math.min(2, Number(style) || 0))] || 'atmospheric';
    const safeBackend = backend === 'pollinations' ? 'pollinations' : 'local';
    const summaries = book.chapters.map((c) => c.summary);
    const illustrations = generateIllustrations(book.spec, summaries, scopeId, styleId, safeBackend);
    const updated: GeneratedBook = { ...book, illustrations };
    booksById.set(book.spec.id, updated);
    res.json(illustrations);
  });

  app.post('/api/qc', (req, res) => {
    const { book } = req.body as { book?: GeneratedBook };
    if (!book?.spec || !book?.manuscript) {
      res.status(400).json({ error: 'Book manuscript required' });
      return;
    }
    const floor = Math.floor((book.spec.target_words || 10000) * 0.85);
    const result = runQC(book.manuscript, book.spec, {
      minWords: floor,
      maxWords: Math.floor((book.spec.target_words || 25000) * 1.35),
    });
    res.json({ qc: result, report_md: formatQCReportMarkdown(book.spec.title, result) });
  });

  app.post('/api/diagnostics/export', (req, res) => {
    const { book } = req.body as { book?: GeneratedBook };
    if (!book?.diagnostics) {
      res.status(400).json({ error: 'Book diagnostics required' });
      return;
    }
    const md = exportDiagnosticBundle(book.spec.title, book.diagnostics);
    const filename = `diagnostic_report_${safeSlug(book.spec.title)}.md`;
    res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
    res.setHeader('Content-Disposition', `attachment; filename="${filename}"`);
    res.send(md);
  });

  app.post('/api/export/:format', async (req, res) => {
    try {
      const { book } = req.body as { book?: GeneratedBook };
      const target = book?.spec ? book : undefined;
      if (!target) {
        res.status(400).json({ error: 'Book payload required' });
        return;
      }
      const slug = safeSlug(target.spec.title);
      const format = req.params.format;

      if (format === 'epub') {
        const buf = await buildEpubBuffer(target);
        res.setHeader('Content-Type', 'application/epub+zip');
        res.setHeader('Content-Disposition', `attachment; filename="${slug}.epub"`);
        res.send(buf);
        return;
      }
      if (format === 'docx') {
        const buf = await buildDocxBuffer(target);
        res.setHeader(
          'Content-Type',
          'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        );
        res.setHeader('Content-Disposition', `attachment; filename="${slug}.docx"`);
        res.send(buf);
        return;
      }
      if (format === 'zip') {
        const buf = await buildPublishPackZip(target);
        res.setHeader('Content-Type', 'application/zip');
        res.setHeader('Content-Disposition', `attachment; filename="${slug}_publish_pack.zip"`);
        res.send(buf);
        return;
      }
      if (format === 'md') {
        res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
        res.setHeader('Content-Disposition', `attachment; filename="${slug}.md"`);
        res.send(target.manuscript);
        return;
      }

      res.status(400).json({ error: `Unsupported export format: ${format}` });
    } catch (err) {
      res.status(500).json({ error: err instanceof Error ? err.message : 'Export failed' });
    }
  });

  if (isProd) {
    const distDir = path.join(__dirname, 'dist');
    app.use(express.static(distDir));
    app.get(/^(?!\/api).*/, (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  } else {
    const vite = await createViteServer({
      server: { middlewareMode: true, allowedHosts: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Slife Strife Publishing Engine running on http://0.0.0.0:${PORT}`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
