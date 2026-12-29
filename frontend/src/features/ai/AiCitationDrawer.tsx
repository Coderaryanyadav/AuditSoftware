"use client";

export interface CitationSource {
  citation_num?: number;
  source_ref: string;
  source_type: string;
  origin?: string;
  title: string;
  excerpt: string;
  relevance_pct?: number;
}

interface Props {
  source: CitationSource | null;
  onClose: () => void;
}

export function AiCitationDrawer({ source, onClose }: Props) {
  if (!source) return null;
  return (
    <aside
      role="dialog"
      aria-modal="true"
      aria-label="Source Citation Details"
      className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-slate-200 bg-white p-5 shadow-xl"
    >
      <div className="flex items-start justify-between gap-2 border-b border-slate-100 pb-3">
        <div>
          <div className="font-mono text-[11px] font-bold text-[#0F2540]">
            [{source.citation_num ?? "?"}] {source.source_ref}
          </div>
          <div className="mt-0.5 text-xs text-slate-500">{source.origin || source.source_type}</div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg border border-slate-200 px-2 py-1 text-xs font-semibold text-slate-600 hover:bg-slate-50"
        >
          Close
        </button>
      </div>
      <div className="mt-4 flex-1 space-y-3 overflow-y-auto">
        <div className="flex items-center gap-2">
          <span className="rounded bg-[#0F2540] px-2 py-0.5 font-mono text-[11px] font-semibold text-white">
            {source.source_type}
          </span>
          {source.relevance_pct !== undefined && (
            <span className="rounded bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-700">
              {source.relevance_pct}% match
            </span>
          )}
        </div>
        <h4 className="text-sm font-bold text-[#0F172A]">{source.title}</h4>
        <div className="rounded-xl border-l-4 border-sky-400 bg-sky-50/50 p-3.5 text-xs leading-relaxed text-slate-800">
          {source.excerpt}
        </div>
      </div>
    </aside>
  );
}
