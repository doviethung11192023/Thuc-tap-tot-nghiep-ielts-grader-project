"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Crosshair, ExternalLink, Loader2, Play, RotateCcw, Send, Square, ThumbsDown, ThumbsUp } from "lucide-react";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import { sendGuideFeedback, streamSiteGuideMessage } from "@/services/site-guide";
import { isAllowedRouteForRole, resolveTargetForRole } from "./guide-target-registry";
import { GuideFormattedText } from "./GuideFormattedText";
import type { GuideActionCommand, GuideRole, GuideRolePack } from "@/types/site-guide";

interface GuideAskTabProps {
  role: GuideRole;
  pack: GuideRolePack;
  currentPath: string;
  botName?: string;
  welcomeMessage?: string;
  quickPromptsOverride?: string[];
}

let _guideMsgSeq = 0;
function nextLocalMsgId(prefix: string): string {
  _guideMsgSeq += 1;
  return `${prefix}-${_guideMsgSeq}`;
}

export function GuideAskTab({
  role,
  pack,
  currentPath,
  botName,
  welcomeMessage,
  quickPromptsOverride,
}: GuideAskTabProps) {
  const router = useRouter();
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const messages = useSiteGuideStore((s) => s.messages);
  const addMessage = useSiteGuideStore((s) => s.addMessage);
  const appendToMessage = useSiteGuideStore((s) => s.appendToMessage);
  const markMessageError = useSiteGuideStore((s) => s.markMessageError);
  const setMessageFeedback = useSiteGuideStore((s) => s.setMessageFeedback);
  const clearMessages = useSiteGuideStore((s) => s.clearMessages);
  const setOpen = useSiteGuideStore((s) => s.setOpen);
  const startSpotlight = useSiteGuideStore((s) => s.startSpotlight);
  const startTour = useSiteGuideStore((s) => s.startTour);

  const lastActionCount = messages[messages.length - 1]?.actions?.length ?? 0;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, streaming, lastActionCount]);

  useEffect(() => () => abortRef.current?.abort(), []);

  const isActionSafe = (act: GuideActionCommand): boolean => {
    if (act.type === "nav") return isAllowedRouteForRole(act.id, role);
    if (act.type === "spotlight") return Boolean(resolveTargetForRole(act.id, role));
    if (act.type === "tour") return pack.tours.some((t) => t.id === act.id);
    return false;
  };

  const handleActionClick = (act: GuideActionCommand) => {
    if (!isActionSafe(act)) return;
    setOpen(false);
    if (act.type === "nav") router.push(act.id);
    else if (act.type === "spotlight") startSpotlight(act.id);
    else if (act.type === "tour") startTour(act.id);
  };

  const handleSend = async (rawText?: string) => {
    const text = (rawText ?? input).trim();
    if (!text || streaming) return;
    if (!rawText) setInput("");

    const userMsgId = nextLocalMsgId("u");
    const assistantTempId = nextLocalMsgId("a");
    const historySnapshot = messages
      .filter((m) => !m.error && m.content.trim())
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content }));

    addMessage({ id: userMsgId, role: "user", content: text, actions: [] });
    addMessage({ id: assistantTempId, role: "assistant", content: "", actions: [] });

    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setStreaming(true);

    try {
      await streamSiteGuideMessage(
        { current_path: currentPath, message: text, history: historySnapshot, portal_context: role },
        {
          onDelta: (delta) => appendToMessage(assistantTempId, delta),
          onDone: (meta) => {
            const safe = (meta.actions || []).filter(isActionSafe);
            appendToMessage(assistantTempId, "", safe);
            if (meta.message_id) {
              useSiteGuideStore.setState((s) => ({
                messages: s.messages.map((m) => (m.id === assistantTempId ? { ...m, id: meta.message_id } : m)),
              }));
            }
          },
          onError: (detail) => markMessageError(assistantTempId, detail),
        },
        ctrl.signal
      );
    } catch (err) {
      if ((err as { name?: string })?.name !== "AbortError") {
        markMessageError(assistantTempId, "Kết nối MoonBot bị gián đoạn, vui lòng thử lại.");
      }
    } finally {
      abortRef.current = null;
      setStreaming(false);
    }
  };

  const handleFeedback = async (msgId: string, rating: "up" | "down") => {
    setMessageFeedback(msgId, rating);
    try {
      await sendGuideFeedback(msgId, rating);
    } catch {
      // Non-blocking feedback
    }
  };

  const prompts = quickPromptsOverride?.length ? quickPromptsOverride : pack.quickPrompts;
  const introText = welcomeMessage?.trim();
  const labelBot = botName || pack.title;

  return (
    <div className="flex flex-col flex-1 min-h-0 h-full">
      <div className="flex items-center justify-between gap-2 pb-2 mb-2 border-b border-slate-100 shrink-0">
        <span className="text-[11px] font-semibold text-slate-600">
          Hỏi luật tính điểm, quy trình hoặc nhờ {labelBot} dẫn đường
        </span>
        {messages.length > 0 && (
          <button
            type="button"
            onClick={clearMessages}
            disabled={streaming}
            aria-label="Làm mới hội thoại"
            className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-semibold text-slate-500 hover:bg-slate-100 hover:text-slate-900 disabled:opacity-40"
          >
            <RotateCcw className="h-3 w-3" /> Mới
          </button>
        )}
      </div>

      <div className="flex-1 min-h-0 overflow-y-auto space-y-2.5 pr-1 pb-4 custom-scrollbar">
        {messages.length === 0 && (
          <div className="space-y-2">
            <p className="text-xs text-slate-700 bg-amber-50/75 border border-amber-200 rounded-xl p-2.5 leading-relaxed">
              {introText || (
                <>
                  Chào bạn! Mình là <strong>{labelBot}</strong>. Hãy chọn câu hỏi mẫu hoặc nhập điều bạn đang thắc mắc về màn hình hiện tại:
                </>
              )}
            </p>
            <div className="flex flex-col gap-1.5">
              {prompts.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => void handleSend(q)}
                  className="text-left rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-800 hover:border-[#932120]/40 hover:bg-amber-50/50 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id} className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}>
            <div
              className={`max-w-[92%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                msg.role === "user"
                  ? "bg-[#932120] text-white font-medium whitespace-pre-wrap"
                  : msg.error
                    ? "border border-rose-200 bg-rose-50 text-rose-800 whitespace-pre-wrap"
                    : "border border-slate-200 bg-white text-slate-800 shadow-2xs"
              }`}
            >
              {msg.role === "user" || msg.error ? (
                msg.content
              ) : msg.content ? (
                <GuideFormattedText text={msg.content} />
              ) : streaming ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin text-[#932120]" />
              ) : (
                ""
              )}
            </div>

            {msg.role === "assistant" && msg.actions.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5 max-w-[96%]">
                {msg.actions.map((act) => (
                  <button
                    key={`${act.type}:${act.id}`}
                    type="button"
                    onClick={() => handleActionClick(act)}
                    className="inline-flex min-h-[34px] items-center gap-1.5 rounded-full border border-amber-300 bg-amber-100 px-3 py-1.5 text-[11px] font-bold leading-snug text-amber-950 hover:bg-amber-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] text-left"
                  >
                    {act.type === "spotlight" ? <Crosshair className="h-3 w-3 shrink-0" /> : act.type === "tour" ? <Play className="h-3 w-3 shrink-0" /> : <ExternalLink className="h-3 w-3 shrink-0" />}
                    <span>{act.label}</span>
                  </button>
                ))}
              </div>
            )}

            {msg.role === "assistant" && msg.content && !msg.error && !msg.id.startsWith("a-") && (
              <div className="mt-1 flex items-center gap-1">
                <button
                  type="button"
                  aria-label="Hữu ích"
                  onClick={() => void handleFeedback(msg.id, "up")}
                  className={`p-1 rounded-lg transition-colors ${msg.feedback === "up" ? "text-emerald-700 bg-emerald-50" : "text-slate-400 hover:text-slate-700"}`}
                >
                  <ThumbsUp className="h-3 w-3" />
                </button>
                <button
                  type="button"
                  aria-label="Chưa ổn"
                  onClick={() => void handleFeedback(msg.id, "down")}
                  className={`p-1 rounded-lg transition-colors ${msg.feedback === "down" ? "text-rose-700 bg-rose-50" : "text-slate-400 hover:text-slate-700"}`}
                >
                  <ThumbsDown className="h-3 w-3" />
                </button>
              </div>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void handleSend();
        }}
        className="mt-2.5 flex items-center gap-1.5 pt-2 border-t border-slate-200 shrink-0"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Nhập câu hỏi về MoonLab..."
          aria-label="Câu hỏi cho MoonBot Hướng dẫn"
          maxLength={600}
          className="flex-1 min-h-[42px] rounded-xl border border-slate-200 bg-white px-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-[#932120] focus:outline-none focus:ring-2 focus:ring-[#932120]/20"
        />
        {streaming ? (
          <button
            type="button"
            onClick={() => abortRef.current?.abort()}
            aria-label="Dừng trả lời"
            className="inline-flex h-[42px] w-[42px] shrink-0 items-center justify-center rounded-xl bg-amber-500 text-white hover:bg-amber-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
          >
            <Square className="h-4 w-4" />
          </button>
        ) : (
          <button
            type="submit"
            disabled={!input.trim()}
            aria-label="Gửi câu hỏi"
            className="inline-flex h-[42px] w-[42px] shrink-0 items-center justify-center rounded-xl bg-[#932120] text-white hover:bg-[#7A1B1A] disabled:opacity-40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
          >
            <Send className="h-4 w-4" />
          </button>
        )}
      </form>
    </div>
  );
}
