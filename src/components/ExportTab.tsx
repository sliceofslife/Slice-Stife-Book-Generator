import { Check, Copy, Download, FileArchive, FileText, Printer } from 'lucide-react';
import { useState } from 'react';
import type { GeneratedBook } from '../../shared/types';
import { downloadBlob } from '../lib/storage';

interface ExportTabProps {
  book: GeneratedBook | null;
  onDownloadExport: (format: 'epub' | 'docx' | 'md' | 'zip') => void;
  exporting: string | null;
}

export function ExportTab({ book, onDownloadExport, exporting }: ExportTabProps) {
  const [copied, setCopied] = useState<string | null>(null);
  const [checks, setChecks] = useState<Record<number, boolean>>({});

  if (!book) {
    return (
      <div className="rounded-lg border border-dashed border-[#d6cec0] bg-white p-12 text-center text-sm text-[#6c6255]">
        Generate a book first to export EPUB, DOCX, Markdown, and the KDP Publish Pack.
      </div>
    );
  }

  const pack = book.publish_pack;
  const copyText = (label: string, text: string) => {
    void navigator.clipboard.writeText(text);
    setCopied(label);
    setTimeout(() => setCopied(null), 1500);
  };

  const downloadJson = () => {
    downloadBlob(
      new Blob([JSON.stringify(pack, null, 2)], { type: 'application/json' }),
      'kdp_metadata.json'
    );
  };

  const checklistLines = pack.checklist_md
    .split('\n')
    .filter((line) => line.trim().startsWith('- [ ]'));

  return (
    <div className="space-y-6">
      {/* Export Actions */}
      <section className="rounded-lg border border-[#dfd7c8] bg-white p-5 no-print">
        <h2 className="mb-1 font-serif-editorial text-lg font-semibold text-[#1f1b16]">
          Export &amp; KDP Publish Pack
        </h2>
        <p className="mb-4 text-xs text-[#6c6255]">
          Download complete retail-ready files and diagnostic reports for &ldquo;{book.spec.title}
          &rdquo;.
        </p>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <button
            onClick={() => onDownloadExport('zip')}
            disabled={exporting !== null}
            className="flex items-center justify-center gap-2 rounded-md bg-[#2b241c] px-4 py-3 text-sm font-medium text-white hover:bg-[#3f3529] disabled:opacity-60"
          >
            <FileArchive className="h-4 w-4" />
            {exporting === 'zip' ? 'Packaging ZIP…' : 'Full Publish Pack (.zip)'}
          </button>
          <button
            onClick={() => onDownloadExport('epub')}
            disabled={exporting !== null}
            className="flex items-center justify-center gap-2 rounded-md border border-[#d6cec0] bg-[#fcfaf6] px-4 py-3 text-sm font-medium text-[#1f1b16] hover:bg-[#f0ebe1] disabled:opacity-60"
          >
            <Download className="h-4 w-4" />
            {exporting === 'epub' ? 'Building EPUB…' : 'Ebook (.epub)'}
          </button>
          <button
            onClick={() => onDownloadExport('docx')}
            disabled={exporting !== null}
            className="flex items-center justify-center gap-2 rounded-md border border-[#d6cec0] bg-[#fcfaf6] px-4 py-3 text-sm font-medium text-[#1f1b16] hover:bg-[#f0ebe1] disabled:opacity-60"
          >
            <Download className="h-4 w-4" />
            {exporting === 'docx' ? 'Building DOCX…' : 'Manuscript (.docx)'}
          </button>
          <button
            onClick={() => onDownloadExport('md')}
            disabled={exporting !== null}
            className="flex items-center justify-center gap-2 rounded-md border border-[#d6cec0] bg-white px-4 py-2.5 text-xs font-medium text-[#3d352c] hover:bg-[#f7f4ee]"
          >
            <FileText className="h-4 w-4" />
            Markdown (.md)
          </button>
          <button
            onClick={downloadJson}
            className="flex items-center justify-center gap-2 rounded-md border border-[#d6cec0] bg-white px-4 py-2.5 text-xs font-medium text-[#3d352c] hover:bg-[#f7f4ee]"
          >
            <Download className="h-4 w-4" />
            kdp_metadata.json
          </button>
          <button
            onClick={() => window.print()}
            className="flex items-center justify-center gap-2 rounded-md border border-[#d6cec0] bg-white px-4 py-2.5 text-xs font-medium text-[#3d352c] hover:bg-[#f7f4ee]"
          >
            <Printer className="h-4 w-4" />
            Print / Save PDF
          </button>
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        {/* Blurb & Metadata */}
        <section className="space-y-4 rounded-lg border border-[#dfd7c8] bg-white p-5">
          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <h3 className="font-serif-editorial text-base font-semibold text-[#1f1b16]">
                Blurb
              </h3>
              <button
                onClick={() => copyText('blurb', pack.blurb)}
                className="inline-flex items-center gap-1 text-xs text-[#6b4d2e] hover:underline"
              >
                {copied === 'blurb' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                {copied === 'blurb' ? 'Copied' : 'Copy'}
              </button>
            </div>
            <p className="rounded border border-[#e7e0d2] bg-[#fcfaf6] p-3 text-sm leading-relaxed text-[#3d352c]">
              {pack.blurb}
            </p>
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <h3 className="font-serif-editorial text-base font-semibold text-[#1f1b16]">
                KDP Keywords ({pack.keywords.length})
              </h3>
              <button
                onClick={() => copyText('kw', pack.keywords.join(', '))}
                className="inline-flex items-center gap-1 text-xs text-[#6b4d2e] hover:underline"
              >
                {copied === 'kw' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                {copied === 'kw' ? 'Copied' : 'Copy'}
              </button>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {pack.keywords.map((k) => (
                <span
                  key={k}
                  className="rounded border border-[#d6cec0] bg-[#f7f4ee] px-2 py-1 text-xs text-[#3d352c]"
                >
                  {k}
                </span>
              ))}
            </div>
          </div>

          <div>
            <h3 className="mb-1.5 font-serif-editorial text-base font-semibold text-[#1f1b16]">
              BISAC Codes
            </h3>
            <div className="flex flex-wrap gap-2 text-xs font-mono text-[#4f463b]">
              {pack.bisac.map((code) => (
                <span key={code} className="rounded border border-[#e0d8ca] bg-[#fcfaf6] px-2 py-1">
                  {code}
                </span>
              ))}
            </div>
          </div>

          <div>
            <h3 className="mb-1.5 font-serif-editorial text-base font-semibold text-[#1f1b16]">
              Cover Brief
            </h3>
            <pre className="whitespace-pre-wrap rounded border border-[#e7e0d2] bg-[#fcfaf6] p-3 text-xs leading-relaxed text-[#3d352c]">
              {pack.cover_brief}
            </pre>
          </div>
        </section>

        {/* Checklist */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
            KDP Publish Checklist
          </h3>
          <div className="space-y-2 text-sm">
            {checklistLines.map((line, i) => {
              const label = line.replace(/^- \[ \]\s*/, '');
              const checked = Boolean(checks[i]);
              return (
                <label
                  key={i}
                  className="flex cursor-pointer items-center gap-2.5 rounded border border-[#f1ece2] px-2.5 py-1.5 hover:bg-[#faf7f1]"
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => setChecks((prev) => ({ ...prev, [i]: !prev[i] }))}
                    className="accent-[#6b4d2e]"
                  />
                  <span className={checked ? 'text-[#8a8072] line-through' : 'text-[#2c261f]'}>
                    {label}
                  </span>
                </label>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
}
