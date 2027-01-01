import { endsCleanly, wordCount } from '../shared/qc';
import type {
  BlackBoxEvent,
  BlackBoxMetricRow,
  BlackBoxRevision,
  BookDiagnostics,
} from '../shared/types';

const SECRET_PATTERNS = [
  /(sk-or-[A-Za-z0-9_-]{6,})/g,
  /(sk-[A-Za-z0-9_-]{12,})/g,
  /(gsk_[A-Za-z0-9_-]{6,})/g,
  /(Bearer\s+[A-Za-z0-9._-]{8,})/gi,
  /(AIza[0-9A-Za-z_-]{20,})/g,
];

const SECRET_KEYS = new Set(['api_key', 'authorization', 'headers', 'key', 'token', 'password', 'secret']);

export function redact<T>(value: T): T {
  if (typeof value === 'string') {
    let out: string = value;
    for (const p of SECRET_PATTERNS) {
      out = out.replace(p, '[REDACTED]');
    }
    return out as T;
  }
  if (Array.isArray(value)) {
    return value.map((v) => redact(v)) as T;
  }
  if (value && typeof value === 'object') {
    const res: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(value as Record<string, unknown>)) {
      res[k] = SECRET_KEYS.has(k.toLowerCase()) ? '[REDACTED]' : redact(v);
    }
    return res as T;
  }
  return value;
}

export class BlackBox {
  public readonly runId: string;
  public readonly title: string;
  private readonly startedAt: number;
  public calls = 0;
  public failedCalls = 0;
  public waitSeconds = 0;
  public readonly events: BlackBoxEvent[] = [];
  public readonly metrics: BlackBoxMetricRow[] = [];
  public readonly revisions: BlackBoxRevision[] = [];
  public readonly errors: string[] = [];

  constructor(title: string) {
    this.title = title;
    const now = new Date();
    this.runId = now.toISOString().replace(/[-:T]/g, '').slice(0, 15);
    this.startedAt = Date.now();
    this.event('run_start', { title });
  }

  private nowIso(): string {
    return new Date().toISOString();
  }

  event(kind: string, data: Record<string, unknown> = {}): void {
    const rec = redact({
      time: this.nowIso(),
      run: this.runId,
      event: kind,
      ...data,
    });
    this.events.push(rec);
  }

  error(where: string, err: unknown): void {
    const msg = err instanceof Error ? `${err.name}: ${err.message}` : String(err);
    const safeMsg = redact(msg).slice(0, 500);
    this.errors.push(`[${this.nowIso()}] ${where}: ${safeMsg}`);
    this.event('error', { where, message: safeMsg });
  }

  metric(row: Omit<BlackBoxMetricRow, 'time'>): void {
    this.metrics.push(redact({ time: this.nowIso(), ...row }));
  }

  revision(
    chapter: number,
    stage: string,
    before: string,
    after: string,
    accepted: boolean,
    note = ''
  ): void {
    const wb = wordCount(before);
    const wa = wordCount(after);
    this.revisions.push(
      redact({
        time: this.nowIso(),
        run: this.runId,
        chapter,
        stage,
        words_before: wb,
        words_after: wa,
        net_change: wa - wb,
        accepted,
        note,
      })
    );
  }

  llmCall(meta: Record<string, unknown>): void {
    this.calls += 1;
    if (meta.ok === false) {
      this.failedCalls += 1;
    }
    this.event('llm_call', meta);
  }

  waited(seconds: number, reason: string): void {
    this.waitSeconds += seconds;
    this.event('wait', { seconds: Math.round(seconds * 10) / 10, reason });
  }

  finalize(
    status: string,
    targetWords: number,
    chapterRows: Array<{ chapter: number; words: number; target: number; ends_cleanly: boolean; note: string }>,
    problems: string[],
    qualityReportMd: string
  ): BookDiagnostics {
    const elapsedSeconds = Math.max(0, Math.round((Date.now() - this.startedAt) / 1000));
    const totalWords = chapterRows.reduce((s, r) => s + r.words, 0);
    const pct = targetWords > 0 ? ((100 * totalWords) / targetWords).toFixed(1) : '0.0';
    const lines = [
      `# Generation report: ${this.title}`,
      '',
      `- Run: ${this.runId}`,
      `- Status: **${status}**`,
      `- Words: ${totalWords.toLocaleString()} of target ${targetWords.toLocaleString()} (${pct}%)`,
      `- Elapsed: ${Math.floor(elapsedSeconds / 60)}m ${elapsedSeconds % 60}s (waiting: ${Math.round(this.waitSeconds)}s)`,
      `- Model calls: ${this.calls} (${this.failedCalls} failed)`,
      '',
      '## Chapters',
      '',
      '| Ch | Words | Target | % | Ends cleanly | Note |',
      '|---:|---:|---:|---:|:---:|---|',
      ...chapterRows.map((r) => {
        const chPct = r.target > 0 ? `${Math.round((100 * r.words) / r.target)}%` : '-';
        return `| ${r.chapter} | ${r.words.toLocaleString()} | ${r.target.toLocaleString()} | ${chPct} | ${
          r.ends_cleanly ? 'yes' : 'NO'
        } | ${r.note} |`;
      }),
    ];
    if (problems.length > 0) {
      lines.push('', '## Problems', '', ...problems.map((p) => `- ${p}`));
    }
    const generationReportMd = redact(lines.join('\n') + '\n');
    this.event('run_end', { status, words: totalWords, target: targetWords, elapsed_s: elapsedSeconds });

    return {
      run_id: this.runId,
      events: this.events,
      metrics: this.metrics,
      revisions: this.revisions,
      errors: this.errors,
      generation_report_md: generationReportMd,
      quality_report_md: redact(qualityReportMd),
      elapsed_seconds: elapsedSeconds,
      wait_seconds: Math.round(this.waitSeconds),
      calls: this.calls,
      failed_calls: this.failedCalls,
    };
  }
}

export function exportDiagnosticBundle(title: string, diag: BookDiagnostics): string {
  const csvHeader =
    'time,chapter,stage,backend,model,seconds,prompt_tokens,completion_tokens,finish_reason,target_words,words_before,words_after,net_change,accepted,truncated,ends_cleanly,note';
  const csvRows = diag.metrics.map((m) =>
    [
      m.time,
      m.chapter,
      m.stage,
      m.backend,
      m.model,
      m.seconds,
      m.prompt_tokens,
      m.completion_tokens,
      m.finish_reason,
      m.target_words,
      m.words_before,
      m.words_after,
      m.net_change,
      m.accepted,
      m.truncated,
      m.ends_cleanly,
      `"${String(m.note || '').replace(/"/g, '""')}"`,
    ].join(',')
  );

  const parts = [
    `# Diagnostic report: ${title}`,
    `Exported ${new Date().toISOString()}`,
    '',
    '## generation_report.md',
    '',
    '```markdown',
    diag.generation_report_md.trim(),
    '```',
    '',
    '## quality_report.md',
    '',
    '```markdown',
    diag.quality_report_md.trim(),
    '```',
    '',
    '## chapter_metrics.csv',
    '',
    '```csv',
    [csvHeader, ...csvRows].join('\n'),
    '```',
    '',
    '## revision_history.json',
    '',
    '```json',
    JSON.stringify(diag.revisions, null, 2),
    '```',
    '',
    '## errors.log',
    '',
    '```',
    diag.errors.length ? diag.errors.join('\n') : '(no errors)',
    '```',
    '',
    '## production_log.jsonl (last 400 events)',
    '',
    '```jsonl',
    ...diag.events.slice(-400).map((e) => JSON.stringify(e)),
    '```',
  ];
  return redact(parts.join('\n'));
}

export { endsCleanly, wordCount };
