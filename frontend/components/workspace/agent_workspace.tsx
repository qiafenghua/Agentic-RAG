"use client";

import { FormEvent, useMemo, useState } from "react";
import { ArrowUpRight, BrainCircuit, DatabaseZap, SearchCode } from "lucide-react";

import { streamChat } from "@/lib/api_client";
import type { SourceSnippet, TimelineEvent } from "@/lib/workspace_types";
import { KnowledgeBasePanel } from "@/components/workspace/knowledge_base_panel";
import { MarkdownRenderer } from "@/components/workspace/markdown_renderer";
import { SourceCitationPanel } from "@/components/workspace/source_citation_panel";
import { TimelineConsole } from "@/components/workspace/timeline_console";

const initialPrompt = "请总结知识库中关于 Agentic RAG 的设计重点，并说明混合检索和查询重写的价值。";

const capabilityCards = [
  {
    title: "自适应检索",
    description: "低相关度自动改写查询并二次召回",
    icon: SearchCode
  },
  {
    title: "层级记忆",
    description: "长对话自动压缩，保留长期上下文",
    icon: BrainCircuit
  },
  {
    title: "混合搜索",
    description: "语义向量 + BM25 共同排序证据片段",
    icon: DatabaseZap
  }
];

export function AgentWorkspace() {
  const [query, setQuery] = useState(initialPrompt);
  const [answer, setAnswer] = useState("");
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [sources, setSources] = useState<SourceSnippet[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const sessionId = useMemo(() => "workspace-demo", []);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setIsStreaming(true);
    setTimeline([]);
    setSources([]);
    setAnswer("");

    try {
      await streamChat(query, sessionId, {
        onTimeline: (eventItem) => {
          setTimeline((current) => [...current, eventItem]);
        },
        onSources: (items) => {
          setSources(items as SourceSnippet[]);
        },
        onAnswer: (content) => {
          setAnswer(content);
        },
        onDone: () => {
          setIsStreaming(false);
        }
      });
    } catch (error) {
      setTimeline((current) => [
        ...current,
        {
          type: "error",
          node: "system",
          title: "请求失败",
          detail: error instanceof Error ? error.message : "发生未知错误",
          status: "error",
          payload: {},
          at: new Date().toISOString()
        }
      ]);
      setIsStreaming(false);
    }
  };

  return (
    <main className="relative mx-auto flex min-h-screen w-full max-w-[1580px] flex-col px-4 py-6 lg:px-6">
      <section
        className="relative overflow-hidden rounded-[40px] border border-white/50 px-6 py-8 shadow-panel lg:px-8"
        style={{
          backgroundImage:
            "linear-gradient(120deg, rgba(255,249,243,0.92) 8%, rgba(255,249,243,0.42) 56%), url('https://images.unsplash.com/photo-1516321497487-e288fb19713f?auto=format&fit=crop&w=1600&q=80')",
          backgroundSize: "cover",
          backgroundPosition: "center"
        }}
      >
        <div className="max-w-3xl">
          <p className="text-xs uppercase tracking-[0.35em] text-ink/45">Agentic RAG Studio</p>
          <h1 className="mt-3 text-4xl font-bold leading-tight lg:text-6xl">
            面向企业 AI Agent 的
            <span className="block text-clay">实时流式工作区</span>
          </h1>
          <p className="mt-4 max-w-2xl text-sm leading-8 text-ink/72 lg:text-base">
            用时间轴直接观察 Planner、Retriever、Tools 和 Synthesizer 的状态推进，同时保留来源证据、知识库入口和长文本压缩结果。
          </p>
        </div>

        <div className="mt-8 grid gap-3 lg:grid-cols-3">
          {capabilityCards.map((card) => {
            const Icon = card.icon;
            return (
              <div
                key={card.title}
                className="panel-surface rounded-3xl px-4 py-4 shadow-panel"
              >
                <div className="flex items-center gap-3">
                  <span className="rounded-2xl bg-clay/10 p-2 text-clay">
                    <Icon className="h-4 w-4" />
                  </span>
                  <div>
                    <p className="font-semibold">{card.title}</p>
                    <p className="mt-1 text-sm text-ink/60">{card.description}</p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section className="mt-6 grid gap-6 xl:grid-cols-[1.25fr_0.75fr]">
        <div className="space-y-6">
          <div className="panel-surface rounded-4xl p-5 shadow-panel">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.28em] text-ink/45">对话输入</p>
                <h2 className="mt-2 text-2xl font-bold">向 Agent 发起任务</h2>
              </div>
              <div className="rounded-full border border-ink/10 bg-white/60 px-3 py-2 text-xs text-ink/60">
                {isStreaming ? "执行中" : "等待输入"}
              </div>
            </div>

            <form className="mt-5 space-y-4" onSubmit={handleSubmit}>
              <textarea
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                className="min-h-[160px] w-full rounded-[28px] border border-ink/10 bg-white/80 px-5 py-4 text-sm leading-7 outline-none transition focus:border-clay"
                placeholder="请输入你要让 Agent 处理的问题"
              />
              <button
                type="submit"
                disabled={isStreaming || query.trim().length === 0}
                className="inline-flex items-center gap-2 rounded-full bg-ink px-5 py-3 text-sm font-medium text-white transition hover:bg-ink/90 disabled:cursor-not-allowed disabled:bg-ink/40"
              >
                开始执行
                <ArrowUpRight className="h-4 w-4" />
              </button>
            </form>
          </div>

          <div className="panel-surface rounded-4xl p-5 shadow-panel">
            <div className="flex items-end justify-between">
              <div>
                <p className="text-xs uppercase tracking-[0.28em] text-ink/45">综合回答</p>
                <h2 className="mt-2 text-2xl font-bold">流式输出结果</h2>
              </div>
            </div>
            <div className="mt-5 min-h-[320px] rounded-[28px] border border-ink/10 bg-white/70 p-5">
              {answer ? (
                <MarkdownRenderer content={answer} />
              ) : (
                <div className="flex h-full min-h-[260px] items-center justify-center text-sm text-ink/50">
                  Agent 执行完成后，答案会以 Markdown 形式呈现在这里，并保留代码高亮。
                </div>
              )}
            </div>
          </div>

          <SourceCitationPanel sources={sources} />
        </div>

        <div className="space-y-6">
          <TimelineConsole events={timeline} />
          <KnowledgeBasePanel />
        </div>
      </section>
    </main>
  );
}

