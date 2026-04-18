"use client";

import type { SourceSnippet } from "@/lib/workspace_types";

type SourceCitationPanelProps = {
  sources: SourceSnippet[];
};

export function SourceCitationPanel({ sources }: SourceCitationPanelProps) {
  return (
    <div className="panel-surface rounded-4xl p-5 shadow-panel">
      <div className="flex items-end justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.28em] text-ink/45">证据片段</p>
          <h2 className="mt-2 text-2xl font-bold">可追溯来源</h2>
        </div>
        <span className="rounded-full border border-ink/10 bg-white/60 px-3 py-2 text-xs text-ink/60">
          {sources.length} 条
        </span>
      </div>

      <div className="mt-5 grid gap-3">
        {sources.length === 0 ? (
          <div className="rounded-3xl border border-dashed border-ink/15 bg-white/40 px-4 py-6 text-sm text-ink/55">
            检索完成后，这里会展示文档片段、页码和混合评分。
          </div>
        ) : null}

        {sources.map((source) => (
          <article
            key={source.chunk_id}
            className="rounded-3xl border border-ink/10 bg-white/70 p-4"
          >
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-base font-semibold">{source.title}</h3>
              <span className="rounded-full bg-clay/10 px-2 py-1 text-xs text-clay">
                P.{source.page ?? 1}
              </span>
              <span className="rounded-full bg-sage/10 px-2 py-1 text-xs text-sage">
                总分 {source.score.toFixed(2)}
              </span>
            </div>
            <p className="mt-3 text-sm leading-7 text-ink/75">{source.content}</p>
            <div className="mt-3 flex flex-wrap gap-2 text-xs text-ink/55">
              <span>语义分 {source.semantic_score.toFixed(2)}</span>
              <span>全文分 {source.lexical_score.toFixed(2)}</span>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
