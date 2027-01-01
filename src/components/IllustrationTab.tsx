import { Download, Loader2, Palette, Sparkles } from 'lucide-react';
import { IMAGE_PROVIDERS, SCOPE_LABELS, STYLE_LABELS } from '../../shared/catalogs';
import type { EffortSettings, GeneratedBook } from '../../shared/types';
import { downloadBlob, svgToDataUrl } from '../lib/storage';

interface IllustrationTabProps {
  book: GeneratedBook | null;
  settings: EffortSettings;
  onChangeSettings: (next: EffortSettings) => void;
  onGenerateIllustrations: () => void;
  loading: boolean;
}

export function IllustrationTab({
  book,
  settings,
  onChangeSettings,
  onGenerateIllustrations,
  loading,
}: IllustrationTabProps) {
  if (!book) {
    return (
      <div className="rounded-lg border border-dashed border-[#d6cec0] bg-white p-12 text-center text-sm text-[#6c6255]">
        Generate a book in the Studio tab first. Illustration Studio builds the cover last from the
        finished manuscript&apos;s art brief.
      </div>
    );
  }

  const illus = book.illustrations;
  const coverSrc =
    illus?.backend === 'pollinations' && illus.coverImageUrl
      ? illus.coverImageUrl
      : illus?.coverSvg
        ? svgToDataUrl(illus.coverSvg)
        : '';

  const handleDownloadCoverSvg = () => {
    if (!illus?.coverSvg) return;
    downloadBlob(
      new Blob([illus.coverSvg], { type: 'image/svg+xml' }),
      `${book.spec.title.toLowerCase().replace(/[^a-z0-9_-]+/g, '_')}_cover.svg`
    );
  };

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <div className="space-y-5 lg:col-span-5">
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <h2 className="mb-1 flex items-center gap-2 font-serif-editorial text-lg font-semibold text-[#1f1b16]">
            <Palette className="h-4.5 w-4.5 text-[#6b4d2e]" />
            Illustration Studio
          </h2>
          <p className="mb-4 text-xs text-[#6c6255]">
            Uses a short art brief (title, hook, chapter summaries) — not the full manuscript.
          </p>

          <div className="space-y-4">
            <div>
              <div className="mb-1 flex justify-between text-xs">
                <span className="font-medium text-[#1f1b16]">Scope</span>
                <span className="font-semibold text-[#6b4d2e]">
                  {SCOPE_LABELS[settings.illustration_scope] || SCOPE_LABELS[0]}
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={2}
                step={1}
                value={settings.illustration_scope}
                onChange={(e) =>
                  onChangeSettings({ ...settings, illustration_scope: Number(e.target.value) })
                }
                className="h-1.5 w-full cursor-pointer appearance-none rounded bg-[#e6dfd2] accent-[#6b4d2e]"
              />
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <span className="font-medium text-[#1f1b16]">Style</span>
                <span className="font-semibold text-[#6b4d2e]">
                  {STYLE_LABELS[settings.illustration_style] || STYLE_LABELS[1]}
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={2}
                step={1}
                value={settings.illustration_style}
                onChange={(e) =>
                  onChangeSettings({ ...settings, illustration_style: Number(e.target.value) })
                }
                className="h-1.5 w-full cursor-pointer appearance-none rounded bg-[#e6dfd2] accent-[#6b4d2e]"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-[#1f1b16]">
                Image backend
              </label>
              <select
                value={settings.image_backend}
                onChange={(e) =>
                  onChangeSettings({
                    ...settings,
                    image_backend: e.target.value as 'local' | 'pollinations',
                  })
                }
                className="w-full rounded border border-[#d6cec0] bg-[#fcfaf6] px-2.5 py-2 text-sm text-[#1f1b16]"
              >
                {IMAGE_PROVIDERS.map((p) => (
                  <option key={p.id} value={p.backend}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex flex-wrap gap-2 pt-1">
              <button
                onClick={onGenerateIllustrations}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-md bg-[#2b241c] px-4 py-2 text-xs font-medium text-white hover:bg-[#3f3529] disabled:opacity-60"
              >
                {loading ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Sparkles className="h-3.5 w-3.5" />
                )}
                Generate Cover / Illustrations
              </button>
              {illus?.coverSvg && (
                <button
                  onClick={handleDownloadCoverSvg}
                  className="inline-flex items-center gap-1.5 rounded-md border border-[#d6cec0] bg-[#f7f4ee] px-3 py-2 text-xs font-medium text-[#3d352c] hover:bg-[#eee8dc]"
                >
                  <Download className="h-3.5 w-3.5" />
                  Cover SVG
                </button>
              )}
            </div>
          </div>
        </section>

        {illus?.brief && (
          <section className="rounded-lg border border-[#dfd7c8] bg-white p-5 text-xs">
            <h3 className="mb-2 font-serif-editorial text-base font-semibold text-[#1f1b16]">
              Art Brief
            </h3>
            <div className="space-y-2 text-[#4f463b]">
              <div>
                <span className="font-semibold text-[#1f1b16]">Cover Prompt:</span>{' '}
                {illus.brief.cover_prompt}
              </div>
              <div className="flex items-center gap-2">
                <span className="font-semibold text-[#1f1b16]">Palette:</span>
                {illus.brief.palette.map((rgb, i) => (
                  <span
                    key={i}
                    className="inline-block h-5 w-8 rounded border border-[#d6cec0]"
                    style={{ backgroundColor: `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})` }}
                    title={`RGB(${rgb.join(', ')})`}
                  />
                ))}
              </div>
              {illus.printPersonality && (
                <pre className="mt-2 whitespace-pre-wrap rounded border border-[#e7e0d2] bg-[#f9f6f0] p-2.5 text-[11px] text-[#3d352c]">
                  {illus.printPersonality}
                </pre>
              )}
            </div>
          </section>
        )}
      </div>

      <div className="space-y-5 lg:col-span-7">
        <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-serif-editorial text-base font-semibold text-[#1f1b16]">
              Cover Preview
            </h3>
            {illus && (
              <span className="text-xs text-[#6c6255]">
                Backend: {illus.backend} · Style: {illus.style}
              </span>
            )}
          </div>
          {coverSrc ? (
            <div className="mx-auto max-w-xs overflow-hidden rounded-md border border-[#d6cec0] shadow-md">
              <img
                src={coverSrc}
                alt={`Cover for ${book.spec.title}`}
                className="block h-auto w-full"
                onError={(e) => {
                  if (illus?.coverSvg) {
                    (e.currentTarget as HTMLImageElement).src = svgToDataUrl(illus.coverSvg);
                  }
                }}
              />
            </div>
          ) : null}
        </section>

        {illus && illus.chapters.length > 0 && (
          <section className="rounded-lg border border-[#dfd7c8] bg-white p-5">
            <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
              Chapter Opener Illustrations ({illus.chapters.length})
            </h3>
            <div className="grid gap-3 sm:grid-cols-2">
              {illus.chapters.map((asset) => {
                const src =
                  illus.backend === 'pollinations' && asset.imageUrl
                    ? asset.imageUrl
                    : svgToDataUrl(asset.svg);
                return (
                  <div
                    key={asset.index}
                    className="overflow-hidden rounded border border-[#e0d8ca] bg-[#fcfaf6]"
                  >
                    <img
                      src={src}
                      alt={asset.label}
                      className="block aspect-video w-full object-cover"
                      onError={(e) => {
                        (e.currentTarget as HTMLImageElement).src = svgToDataUrl(asset.svg);
                      }}
                    />
                    <div className="px-2.5 py-1.5 text-[11px] font-medium text-[#4f463b]">
                      {asset.label}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
