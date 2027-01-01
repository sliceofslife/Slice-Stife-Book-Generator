import { CheckCircle2, ExternalLink, Info, Server, X } from 'lucide-react';
import { IMAGE_PROVIDERS, PRIVACY_NOTICE } from '../../shared/catalogs';
import type { ProviderStatus } from '../../shared/types';

interface ProvidersModalProps {
  open: boolean;
  onClose: () => void;
  providers: ProviderStatus[];
}

export function ProvidersModal({ open, onClose, providers }: ProvidersModalProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 no-print">
      <div className="max-h-[88vh] w-full max-w-3xl overflow-y-auto rounded-lg border border-[#d6cec0] bg-[#fcfaf6] shadow-2xl">
        <div className="sticky top-0 flex items-center justify-between border-b border-[#e4ddd0] bg-[#fcfaf6] px-6 py-4">
          <div className="flex items-center gap-2.5">
            <Server className="h-5 w-5 text-[#6b4d2e]" />
            <div>
              <h2 className="font-serif-editorial text-lg font-semibold text-[#1f1b16]">
                Backend &amp; Provider Guide
              </h2>
              <p className="text-xs text-[#6c6255]">
                Read-only server status for LLM and illustration providers
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded p-1.5 text-[#6c6255] hover:bg-[#efeae0] hover:text-[#1f1b16]"
            aria-label="Close"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-6 p-6">
          <div className="flex items-start gap-3 rounded-md border border-[#d6cec0] bg-[#f3eee4] p-3.5 text-sm text-[#3d352c]">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#6b4d2e]" />
            <p>{PRIVACY_NOTICE}</p>
          </div>

          <section>
            <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
              Text Generation Providers
            </h3>
            <div className="space-y-3">
              {providers.map((p) => (
                <div
                  key={p.id}
                  className="rounded-md border border-[#e0d8ca] bg-white p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-[#1f1b16]">{p.name}</span>
                      <span className="rounded border border-[#d6cec0] bg-[#f7f4ee] px-1.5 py-0.5 text-[11px] font-medium text-[#5c5346]">
                        {p.free ? 'Free / Freemium' : 'Paid'}
                      </span>
                    </div>
                    <span
                      className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium ${
                        p.configured
                          ? 'bg-[#e6f2ea] text-[#1f5c35]'
                          : 'bg-[#f1ede5] text-[#6c6255]'
                      }`}
                    >
                      {p.configured && <CheckCircle2 className="h-3.5 w-3.5" />}
                      {p.id === 'template'
                        ? 'Always ready'
                        : p.configured
                          ? 'Configured on server'
                          : `Set ${p.env_var}`}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-[#5b5247]">{p.notes}</p>
                  <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-[#6c6255]">
                    <span>Default model: <code className="text-[#3d352c]">{p.model_default}</code></span>
                    {p.env_var && (
                      <span>Env var: <code className="text-[#3d352c]">{p.env_var}</code></span>
                    )}
                    {p.docs_url && (
                      <a
                        href={p.docs_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-[#6b4d2e] hover:underline"
                      >
                        Docs <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section>
            <h3 className="mb-3 font-serif-editorial text-base font-semibold text-[#1f1b16]">
              Cover &amp; Illustration Providers
            </h3>
            <div className="grid gap-3 sm:grid-cols-2">
              {IMAGE_PROVIDERS.map((img) => (
                <div
                  key={img.id}
                  className="rounded-md border border-[#e0d8ca] bg-white p-4"
                >
                  <div className="font-medium text-[#1f1b16]">{img.name}</div>
                  <p className="mt-1 text-xs text-[#5b5247]">{img.free_tier}</p>
                  <p className="mt-1.5 text-[11px] text-[#6c6255]">{img.good_for}</p>
                </div>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
