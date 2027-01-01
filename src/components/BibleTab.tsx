import { Check, Download, Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';
import type { BookBible } from '../../shared/types';
import { downloadBlob } from '../lib/storage';

interface BibleTabProps {
  bible: BookBible;
  onUpdateBible: (next: BookBible) => void;
  onClearBible: () => void;
}

export function BibleTab({ bible, onUpdateBible, onClearBible }: BibleTabProps) {
  const [placeName, setPlaceName] = useState('');
  const [placeDesc, setPlaceDesc] = useState('');
  const [threadText, setThreadText] = useState('');

  const addPlace = () => {
    const name = placeName.trim();
    if (!name) return;
    onUpdateBible({
      ...bible,
      places: {
        ...bible.places,
        [name]: {
          description: placeDesc.trim(),
          first_seen: bible.books[0]?.title || 'Manual entry',
        },
      },
    });
    setPlaceName('');
    setPlaceDesc('');
  };

  const addThread = () => {
    const text = threadText.trim();
    if (!text) return;
    onUpdateBible({
      ...bible,
      open_threads: [
        ...bible.open_threads,
        { text, opened_in: bible.books[0]?.title || 'Manual entry', status: 'open' },
      ],
    });
    setThreadText('');
  };

  const toggleThread = (idx: number) => {
    const updated = bible.open_threads.map((t, i) =>
      i === idx ? { ...t, status: t.status === 'open' ? ('closed' as const) : ('open' as const) } : t
    );
    onUpdateBible({ ...bible, open_threads: updated });
  };

  const exportJson = () => {
    downloadBlob(
      new Blob([JSON.stringify(bible, null, 2)], { type: 'application/json' }),
      'book_bible.json'
    );
  };

  const openThreadsCount = bible.open_threads.filter((t) => t.status === 'open').length;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#dfd7c8] bg-white p-4">
        <div className="text-sm text-[#3d352c]">
          <strong className="font-serif-editorial text-base text-[#1f1b16]">Book Bible</strong>
          <span className="ml-3 text-xs text-[#6c6255]">
            {bible.books.length} books · {Object.keys(bible.characters).length} characters ·{' '}
            {Object.keys(bible.places).length} places · {openThreadsCount} open threads
          </span>
        </div>
        <div className="flex gap-2">
          <button
            onClick={exportJson}
            className="inline-flex items-center gap-1.5 rounded border border-[#d6cec0] bg-[#f7f4ee] px-3 py-1.5 text-xs font-medium text-[#3d352c] hover:bg-[#eee8dc]"
          >
            <Download className="h-3.5 w-3.5" />
            Export JSON
          </button>
          <button
            onClick={onClearBible}
            className="inline-flex items-center gap-1.5 rounded border border-[#e3c8c8] bg-white px-3 py-1.5 text-xs font-medium text-[#8b2c2c] hover:bg-[#fdf2f2]"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear Bible
          </button>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        {/* Books */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
            Registered Books ({bible.books.length})
          </h3>
          {bible.books.length === 0 ? (
            <p className="text-xs text-[#6c6255]">No books registered yet.</p>
          ) : (
            <div className="space-y-2.5">
              {bible.books.map((b) => (
                <div key={b.id || b.title} className="rounded border border-[#e7e0d2] bg-[#fcfaf6] p-3 text-xs">
                  <div className="font-semibold text-[#1f1b16]">{b.title}</div>
                  <div className="text-[#6c6255]">
                    {b.genre} · {b.niche} · {b.word_count.toLocaleString()} words
                  </div>
                  {b.premise && <p className="mt-1 italic text-[#4f463b]">{b.premise}</p>}
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Characters */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
            Characters ({Object.keys(bible.characters).length})
          </h3>
          {Object.keys(bible.characters).length === 0 ? (
            <p className="text-xs text-[#6c6255]">Characters are captured automatically after each book.</p>
          ) : (
            <div className="max-h-72 space-y-2 overflow-y-auto">
              {Object.entries(bible.characters).map(([name, info]) => (
                <div key={name} className="flex items-baseline justify-between border-b border-[#efe9dd] pb-1.5 text-xs">
                  <div>
                    <span className="font-semibold text-[#1f1b16]">{name}</span>{' '}
                    <span className="text-[#6c6255]">({info.role || 'cast'})</span>
                  </div>
                  <span className="text-[11px] text-[#7a6f61]">{info.first_seen}</span>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Places */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
            Places ({Object.keys(bible.places).length})
          </h3>
          <div className="mb-3 flex flex-wrap gap-2">
            <input
              type="text"
              value={placeName}
              onChange={(e) => setPlaceName(e.target.value)}
              placeholder="Place name"
              className="flex-1 rounded border border-[#d6cec0] bg-[#fcfaf6] px-2.5 py-1.5 text-xs"
            />
            <input
              type="text"
              value={placeDesc}
              onChange={(e) => setPlaceDesc(e.target.value)}
              placeholder="Description"
              className="flex-1 rounded border border-[#d6cec0] bg-[#fcfaf6] px-2.5 py-1.5 text-xs"
            />
            <button
              onClick={addPlace}
              className="inline-flex items-center gap-1 rounded bg-[#2b241c] px-2.5 py-1.5 text-xs font-medium text-white"
            >
              <Plus className="h-3.5 w-3.5" /> Add
            </button>
          </div>
          {Object.keys(bible.places).length === 0 ? (
            <p className="text-xs text-[#6c6255]">No places recorded yet.</p>
          ) : (
            <div className="space-y-1.5 text-xs">
              {Object.entries(bible.places).map(([name, info]) => (
                <div key={name} className="border-b border-[#efe9dd] pb-1.5">
                  <span className="font-semibold text-[#1f1b16]">{name}</span>
                  {info.description && <span className="ml-2 text-[#5c5346]">{info.description}</span>}
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Open Threads */}
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
            Plot Threads ({bible.open_threads.length})
          </h3>
          <div className="mb-3 flex gap-2">
            <input
              type="text"
              value={threadText}
              onChange={(e) => setThreadText(e.target.value)}
              placeholder="Add an open series thread..."
              className="flex-1 rounded border border-[#d6cec0] bg-[#fcfaf6] px-2.5 py-1.5 text-xs"
            />
            <button
              onClick={addThread}
              className="inline-flex items-center gap-1 rounded bg-[#2b241c] px-2.5 py-1.5 text-xs font-medium text-white"
            >
              <Plus className="h-3.5 w-3.5" /> Add
            </button>
          </div>
          {bible.open_threads.length === 0 ? (
            <p className="text-xs text-[#6c6255]">No open threads yet.</p>
          ) : (
            <div className="space-y-1.5 text-xs">
              {bible.open_threads.map((t, idx) => (
                <button
                  key={`${t.text}-${idx}`}
                  onClick={() => toggleThread(idx)}
                  className="flex w-full items-center justify-between rounded border border-[#ebe4d7] bg-[#fcfaf6] px-2.5 py-1.5 text-left hover:bg-[#f2ece1]"
                >
                  <span className={t.status === 'closed' ? 'text-[#8a8072] line-through' : 'text-[#1f1b16]'}>
                    {t.text}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[10px] font-semibold uppercase text-[#6b4d2e]">
                    {t.status === 'closed' && <Check className="h-3 w-3" />}
                    {t.status}
                  </span>
                </button>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Originality avoid-list */}
      <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
        <h3 className="mb-2 font-serif-editorial text-base font-semibold text-[#1f1b16]">
          Originality Avoid-List (Forbidden Beats &amp; Used Titles)
        </h3>
        <div className="grid gap-4 text-xs sm:grid-cols-2">
          <div>
            <div className="mb-1 font-semibold text-[#5c5346]">Used Titles ({bible.used_titles.length})</div>
            <div className="rounded border border-[#e7e0d2] bg-[#fcfaf6] p-2.5 text-[#3d352c]">
              {bible.used_titles.length ? bible.used_titles.join(' · ') : 'None yet'}
            </div>
          </div>
          <div>
            <div className="mb-1 font-semibold text-[#5c5346]">
              Forbidden Beats / Niches ({bible.forbidden_beats.length})
            </div>
            <div className="rounded border border-[#e7e0d2] bg-[#fcfaf6] p-2.5 text-[#3d352c]">
              {bible.forbidden_beats.length ? bible.forbidden_beats.join(' · ') : 'None yet'}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
