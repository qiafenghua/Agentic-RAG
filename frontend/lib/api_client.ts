import type { KnowledgeDocument, TimelineEvent } from "@/lib/workspace_types";

const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

type StreamHandlers = {
  onTimeline: (event: TimelineEvent) => void;
  onSources: (items: unknown[]) => void;
  onAnswer: (content: string) => void;
  onDone: () => void;
};

export async function streamChat(
  query: string,
  sessionId: string,
  handlers: StreamHandlers
) {
  const response = await fetch(`${apiBaseUrl}/api/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      query,
      session_id: sessionId,
      top_k: 6
    })
  });

  if (!response.ok || !response.body) {
    throw new Error("流式请求失败");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      handlers.onDone();
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const segments = buffer.split("\n\n");
    buffer = segments.pop() ?? "";

    for (const segment of segments) {
      const eventLine = segment
        .split("\n")
        .find((line) => line.startsWith("event:"));
      const dataLine = segment
        .split("\n")
        .find((line) => line.startsWith("data:"));

      if (!eventLine || !dataLine) {
        continue;
      }

      const eventName = eventLine.replace("event:", "").trim();
      const payload = JSON.parse(dataLine.replace("data:", "").trim());

      if (eventName === "timeline") {
        handlers.onTimeline(payload as TimelineEvent);
      }
      if (eventName === "sources") {
        handlers.onSources(((payload as TimelineEvent).payload.items as unknown[]) ?? []);
      }
      if (eventName === "answer") {
        handlers.onAnswer(String((payload as TimelineEvent).payload.content ?? ""));
      }
      if (eventName === "done") {
        handlers.onDone();
      }
    }
  }
}

export async function listKnowledgeDocuments(): Promise<KnowledgeDocument[]> {
  const response = await fetch(`${apiBaseUrl}/api/knowledge/documents`, {
    cache: "no-store"
  });
  if (!response.ok) {
    throw new Error("获取知识库列表失败");
  }
  return response.json();
}

export async function uploadKnowledgePdf(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${apiBaseUrl}/api/knowledge/upload`, {
    method: "POST",
    body: formData
  });
  if (!response.ok) {
    throw new Error("上传 PDF 失败");
  }
  return response.json();
}

