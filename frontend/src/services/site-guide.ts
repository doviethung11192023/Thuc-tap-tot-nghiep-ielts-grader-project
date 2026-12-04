import apiClient, { getFreshAccessToken } from "@/lib/api-client";
import type { GuideActionCommand, GuideRole } from "@/types/site-guide";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export interface GuideStreamPayload {
  current_path: string;
  message: string;
  history: { role: "user" | "assistant"; content: string }[];
  portal_context: GuideRole;
}

export interface GuideStreamDoneMeta {
  message_id: string;
  actions: GuideActionCommand[];
  provider?: string;
  model?: string;
  failover_used?: boolean;
}

export async function sendGuideFeedback(messageId: string, rating: "up" | "down"): Promise<void> {
  await apiClient.post("/api/v1/guide/feedback", { message_id: messageId, rating });
}

export async function streamSiteGuideMessage(
  payload: GuideStreamPayload,
  callbacks: {
    onDelta: (text: string) => void;
    onDone: (meta: GuideStreamDoneMeta) => void;
    onError: (detail: string) => void;
  },
  signal?: AbortSignal
): Promise<void> {
  const token = await getFreshAccessToken();
  const resp = await fetch(`${API_BASE}/api/v1/guide/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal,
  });

  if (!resp.ok || !resp.body) {
    let detail = `Không thể kết nối MoonBot Hướng dẫn (HTTP ${resp.status})`;
    try {
      const errJson = await resp.json();
      if (typeof errJson?.detail === "string") detail = errJson.detail;
    } catch {
      // Ignore parse failure
    }
    callbacks.onError(detail);
    return;
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let currentEvent = "message";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) {
        currentEvent = "message";
        continue;
      }
      if (line.startsWith("event:")) {
        currentEvent = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        try {
          const data = JSON.parse(line.slice(5).trim());
          if (currentEvent === "delta" && data.text) callbacks.onDelta(String(data.text));
          else if (currentEvent === "done") callbacks.onDone(data as GuideStreamDoneMeta);
          else if (currentEvent === "error") callbacks.onError(String(data.detail || "Lỗi MoonBot"));
        } catch {
          // Ignore malformed JSON chunk
        }
      }
    }
  }
}
