import { AlertTriangle, CheckCircle2, Download, FileCheck2, RefreshCw } from 'lucide-react';
import type { GeneratedBook } from '../../shared/types';

interface DiagnosticsTabProps {
  book: GeneratedBook | null;
  onRerunQC: () => void;
  onExportDiagnostics: () => void;
  busy: boolean;
}

export function DiagnosticsTab({
  book,
  onRerunQC,
  onExportDiagnostics,
  busy,
}: DiagnosticsTabProps) {
  if (!book) {
    return (
      <div className="rounded-lg border border-dashed border-[#d6cec0] bg-white p-12 text-center text-sm text-[#6c6255]">
        Generate a book first to inspect Quality Control checks and Production Black Box telemetry.
      </div>
    );
  }

  const { qc, diagnostics } = book;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#dfd7c8] bg-white p-4">
        <div className="flex items-center gap-2.5">
          {qc.passed ? (
            <CheckCircle2 className="h-5 w-5 text-[#1f5c35]" />
          ) : (
            <AlertTriangle className="h-5 w-5 text-[#8a5b0c]" />
          )}
          <div>
            <div className="font-serif-editorial text-base font-semibold text-[#1f1b16]">
              QC Status: {qc.passed ? 'PASS' : `ISSUES (${qc.issues.length})`}
            </div>
            <div className="text-xs text-[#6c6255]">
              Run {diagnostics.run_id} · {diagnostics.calls} model calls ({diagnostics.failed_calls}{' '}
              failed) · {Math.floor(diagnostics.elapsed_seconds / 60)}m{' '}
              {diagnostics.elapsed_seconds % 60}s
            </div>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={onRerunQC}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded border border-[#d6cec0] bg-[#f7f4ee] px-3 py-1.5 text-xs font-medium text-[#3d352c] hover:bg-[#eee8dc]"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Re-run QC
          </button>
          <button
            onClick={onExportDiagnostics}
            className="inline-flex items-center gap-1.5 rounded bg-[#2b241c] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[#3f3529]"
          >
            <Download className="h-3.5 w-3.5" />
            Export Diagnostic Report (.md)
          </button>
        </div>
      </div>

      {/* Metrics summary */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {[
          ['Words', qc.word_count.toLocaleString()],
          ['Chapters', String(qc.metrics.chapters_detected)],
          ['Truncated', String(qc.metrics.truncated_chapters)],
          ['AI Phrases', String(qc.metrics.ai_phrase_hits)],
          ['Canned Filler', String(qc.metrics.filler_hits)],
          ['Avg Sent Len', `${qc.metrics.avg_sentence_words}w`],
        ].map(([label, val]) => (
          <div key={label} className="rounded-md border border-[#dfd7c8] bg-white p-3 text-center">
            <div className="text-lg font-semibold text-[#1f1b16]">{val}</div>
            <div className="text-[11px] text-[#6c6255]">{label}</div>
          </div>
        ))}
      </div>

      {/* QC Issues */}
      <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
        <h3 className="mb-2.5 flex items-center gap-2 font-serif-editorial text-base font-semibold text-[#1f1b16]">
          <FileCheck2 className="h-4 w-4 text-[#6b4d2e]" />
          Quality Assurance Findings
        </h3>
        {qc.issues.length === 0 ? (
          <p className="text-sm text-[#1f5c35]">No issues flagged across word count, endings, repetition, filler, or cast checks.</p>
        ) : (
          <ul className="space-y-1.5 text-xs text-[#5c3d0c]">
            {qc.issues.map((issue, idx) => (
              <li key={idx} className="rounded border border-[#edd9b1] bg-[#fdf7ea] px-3 py-1.5">
                {issue}
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Chapter metrics table */}
      <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
        <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
          Black Box — Chapter Metrics ({diagnostics.metrics.length})
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#dfd7c8] text-[11px] uppercase text-[#6c6255]">
                <th className="py-2 pr-3">Ch</th>
                <th className="py-2 pr-3">Stage</th>
                <th className="py-2 pr-3">Backend</th>
                <th className="py-2 pr-3">Before</th>
                <th className="py-2 pr-3">After</th>
                <th className="py-2 pr-3">Target</th>
                <th className="py-2 pr-3">Clean End</th>
                <th className="py-2 pr-3">Accepted</th>
                <th className="py-2">Note</th>
              </tr>
            </thead>
            <tbody>
              {diagnostics.metrics.map((m, idx) => (
                <tr key={idx} className="border-b border-[#f1ece2] last:border-0">
                  <td className="py-1.5 pr-3 font-medium">{m.chapter}</td>
                  <td className="py-1.5 pr-3">{m.stage}</td>
                  <td className="py-1.5 pr-3 text-[#6c6255]">{m.backend}</td>
                  <td className="py-1.5 pr-3">{m.words_before}</td>
                  <td className="py-1.5 pr-3 font-medium">{m.words_after}</td>
                  <td className="py-1.5 pr-3 text-[#6c6255]">{m.target_words}</td>
                  <td className="py-1.5 pr-3">
                    <span className={m.ends_cleanly ? 'text-[#1f5c35]' : 'font-semibold text-[#9b3a3a]'}>
                      {m.ends_cleanly ? 'yes' : 'NO'}
                    </span>
                  </td>
                  <td className="py-1.5 pr-3">{m.accepted ? 'yes' : 'no'}</td>
                  <td className="py-1.5 text-[#6c6255]">{m.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Revision History */}
      {diagnostics.revisions.length > 0 && (
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
            Revision History (Polish Length Gate)
          </h3>
          <div className="space-y-1.5 text-xs">
            {diagnostics.revisions.map((r, i) => (
              <div
                key={i}
                className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#ebe4d7] bg-[#fcfaf6] px-3 py-2"
              >
                <div>
                  <span className="font-semibold">Ch {r.chapter}</span> · {r.stage} ·{' '}
                  {r.words_before} → {r.words_after} words ({r.net_change >= 0 ? '+' : ''}
                  {r.net_change})
                </div>
                <span
                  className={`font-semibold ${r.accepted ? 'text-[#1f5c35]' : 'text-[#8a5b0c]'}`}
                >
                  {r.accepted ? 'ACCEPTED' : 'REJECTED'} — {r.note}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
