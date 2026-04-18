"use client";

import { useEffect, useRef, useState } from "react";
import { FileText, Inbox, LoaderCircle } from "lucide-react";

import { listKnowledgeDocuments, uploadKnowledgePdf } from "@/lib/api_client";
import type { KnowledgeDocument } from "@/lib/workspace_types";

export function KnowledgeBasePanel() {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isPending, setIsPending] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [statusText, setStatusText] = useState("等待上传新的 PDF 文档");

  useEffect(() => {
    void refreshDocuments();
  }, []);

  const refreshDocuments = async () => {
    setIsPending(true);
    try {
      const nextDocuments = await listKnowledgeDocuments();
      setDocuments(nextDocuments);
    } catch {
      setStatusText("暂时无法读取知识库列表，请先启动后端。");
    } finally {
      setIsPending(false);
    }
  };

  const handleUpload = async (file: File) => {
    setIsPending(true);
    setStatusText(`正在处理 ${file.name}`);
    try {
      await uploadKnowledgePdf(file);
      setStatusText(`${file.name} 已完成解析与向量化`);
      await refreshDocuments();
    } finally {
      setIsPending(false);
      setIsDragging(false);
    }
  };

  return (
    <div className="panel-surface rounded-4xl overflow-hidden shadow-panel">
      <div
        className="relative overflow-hidden border-b border-ink/10 px-5 py-5"
        style={{
          backgroundImage:
            "linear-gradient(135deg, rgba(255,250,244,0.62), rgba(255,250,244,0.18)), url('https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1200&q=80')",
          backgroundSize: "cover",
          backgroundPosition: "center"
        }}
      >
        <p className="text-xs uppercase tracking-[0.28em] text-ink/45">知识库管理</p>
        <h2 className="mt-2 text-2xl font-bold">PDF 向量化入口</h2>
        <p className="mt-2 max-w-xl text-sm leading-7 text-ink/70">
          支持拖拽上传 PDF，后端会执行文本提取、OCR 补偿、切块、嵌入与混合索引更新。
        </p>
      </div>

      <div className="p-5">
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          onDragOver={(event) => {
            event.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={async (event) => {
            event.preventDefault();
            const file = event.dataTransfer.files?.[0];
            if (!file) return;
            await handleUpload(file);
          }}
          className={`flex w-full items-center justify-center gap-3 rounded-[28px] border border-dashed px-5 py-8 text-left transition ${
            isDragging
              ? "border-clay bg-white"
              : "border-ink/20 bg-white/70 hover:border-clay hover:bg-white"
          }`}
        >
          <Inbox className="h-5 w-5 text-clay" />
          <div>
            <p className="font-semibold">拖拽或点击上传 PDF</p>
            <p className="mt-1 text-sm text-ink/60">{statusText}</p>
          </div>
          {isPending ? <LoaderCircle className="ml-auto h-4 w-4 animate-spin" /> : null}
        </button>
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={async (event) => {
            const file = event.target.files?.[0];
            if (!file) return;
            await handleUpload(file);
            event.target.value = "";
          }}
        />

        <div className="mt-5 space-y-3">
          {documents.length === 0 ? (
            <div className="rounded-3xl bg-ink/[0.035] px-4 py-5 text-sm text-ink/55">
              当前还没有索引文档。
            </div>
          ) : null}

          {documents.map((document) => (
            <div
              key={document.document_id}
              className="flex items-center gap-3 rounded-3xl border border-ink/10 bg-white/70 px-4 py-4"
            >
              <span className="rounded-2xl bg-ink/[0.05] p-2">
                <FileText className="h-4 w-4" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{document.title}</p>
                <p className="mt-1 text-xs text-ink/55">{document.chunks} 个切块</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
