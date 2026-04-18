export type TimelineEvent = {
  type: "timeline" | "sources" | "answer" | "done" | "error";
  node: string;
  title: string;
  detail: string;
  status: "running" | "completed" | "warning" | "error";
  payload: Record<string, unknown>;
  at: string;
};

export type SourceSnippet = {
  document_id: string;
  chunk_id: string;
  title: string;
  content: string;
  score: number;
  semantic_score: number;
  lexical_score: number;
  source_path?: string;
  page?: number;
};

export type KnowledgeDocument = {
  document_id: string;
  title: string;
  chunks: number;
  source_path: string;
};

