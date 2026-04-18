"use client";

import clsx from "clsx";
import { ChevronDown, Clock3 } from "lucide-react";

import type { TimelineEvent } from "@/lib/workspace_types";

type TimelineConsoleProps = {
  events: TimelineEvent[];
};

export function TimelineConsole({ events }: TimelineConsoleProps) {
  return (
    <div className="panel-surface rounded-4xl p-5 shadow-panel">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.28em] text-ink/45">实时链路</p>
          <h2 className="mt-2 text-2xl font-bold">Agent 处理进度</h2>
        </div>
        <div className="rounded-full border border-ink/10 bg-white/60 px-3 py-2 text-xs text-ink/60">
          {events.length} 个事件
        </div>
      </div>

      <div className="mt-5 space-y-3">
        {events.length === 0 ? (
          <div className="rounded-3xl border border-dashed border-ink/15 bg-white/40 px-4 py-6 text-sm text-ink/55">
            提交问题后，这里会按时间轴展示规划、检索、重写查询、工具调用和综合回答等步骤。
          </div>
        ) : null}

        {events.map((event, index) => (
          <details
            key={`${event.node}-${event.at}-${index}`}
            open={index === events.length - 1}
            className="group rounded-3xl border border-ink/10 bg-white/65 p-4"
          >
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <span
                  className={clsx(
                    "mt-1 inline-flex h-9 w-9 items-center justify-center rounded-2xl",
                    event.status === "warning" && "bg-amber-100 text-amber-700",
                    event.status === "error" && "bg-red-100 text-red-700",
                    event.status === "completed" && "bg-emerald-100 text-emerald-700",
                    event.status === "running" && "bg-sky-100 text-sky-700"
                  )}
                >
                  <Clock3 className="h-4 w-4" />
                </span>
                <div>
                  <div className="flex items-center gap-2">
                    <p className="font-semibold">{event.title}</p>
                    <span className="rounded-full border border-ink/10 px-2 py-0.5 text-[11px] uppercase tracking-[0.2em] text-ink/45">
                      {event.node}
                    </span>
                  </div>
                  <p className="mt-1 text-sm text-ink/65">{event.detail}</p>
                </div>
              </div>
              <ChevronDown className="h-4 w-4 transition-transform group-open:rotate-180" />
            </summary>
            <div className="mt-4 rounded-2xl bg-ink/[0.035] p-3 text-sm text-ink/70">
              <pre className="overflow-x-auto whitespace-pre-wrap break-words font-mono text-xs">
                {JSON.stringify(event.payload, null, 2)}
              </pre>
            </div>
          </details>
        ))}
      </div>
    </div>
  );
}

