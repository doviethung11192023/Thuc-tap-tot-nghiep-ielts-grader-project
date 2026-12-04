"use client";

import React, { useMemo, useState } from "react";
import { Mic, MicOff, MessageSquareText, BarChart3 } from "lucide-react";
import type {
  SpeakingDetailJson,
  SpeakingEditItem,
  WorkspaceAnnotation,
  WorkspaceQuestionItem,
} from "@/types";
import { QUESTION_METRIC_META, formatMs } from "@/components/exam/speaking/speaking-detail-types";
import { SpeakingPromptDisplay } from "@/components/exam/speaking/speaking-prompt-card";
import { ExpertSpeakingAudioPlayer } from "./ExpertSpeakingAudioPlayer";
import { ExpertSpeakingTranscriptEditor } from "./ExpertSpeakingTranscriptEditor";
import { ExpertSpeakingAnnotationsTab } from "./ExpertSpeakingAnnotationsTab";
import { ExpertSpeakingAnalysisTab } from "./ExpertSpeakingAnalysisTab";

interface Props {
  questions: WorkspaceQuestionItem[];
  annotations: WorkspaceAnnotation[];
  onChangeAnnotations: (updated: WorkspaceAnnotation[]) => void;
  detailJson: SpeakingDetailJson;
  onChangeDetailJson: (updated: SpeakingDetailJson) => void;
  activeQuestionIdx: number;
  setActiveQuestionIdx: (idx: number) => void;
}

export default function SpeakingAudioWorkspace({
  questions,
  annotations,
  onChangeAnnotations,
  detailJson,
  onChangeDetailJson,
  activeQuestionIdx,
  setActiveQuestionIdx,
}: Props) {
  const currentQ = questions[activeQuestionIdx] || questions[0];
  const [activeBottomTab, setActiveBottomTab] = useState<"annotations" | "analysis">("annotations");
  const [seekTrigger, setSeekTrigger] = useState<{ sec: number; nonce: number } | null>(null);
  const [pauseNonce, setPauseNonce] = useState(0);

  const groupedParts = useMemo(() => {
    const map = new Map<number, Array<{ q: WorkspaceQuestionItem; idx: number }>>();
    questions.forEach((q, idx) => {
      const p = q.part_number || 1;
      const list = map.get(p) || [];
      list.push({ q, idx });
      map.set(p, list);
    });
    return Array.from(map.entries()).sort((a, b) => a[0] - b[0]);
  }, [questions]);

  if (!currentQ) {
    return (
      <div className="bg-white rounded-2xl border border-zinc-200 p-8 text-center text-xs text-zinc-500">
        Không tìm thấy câu trả lời Speaking cho bài thi này.
      </div>
    );
  }

  const playableSrc = currentQ.audio_url || (currentQ.audio_key?.startsWith("http") ? currentQ.audio_key : null);
  const qAnnotations = annotations.filter((a) => a.response_id === currentQ.response_id);
  const textAnnotations = qAnnotations.filter((a) => a.start_pos != null && a.end_pos != null);
  const metrics = currentQ.metrics ?? {};
  const availableMetrics = QUESTION_METRIC_META.filter((m) => metrics[m.key] !== undefined);
  const currentEdits = detailJson.responses?.[currentQ.response_id]?.edits ?? currentQ.edits ?? [];
  const currentHints = currentQ.pronunciation_hints ?? [];

  const handleUpdateEdits = (nextEdits: SpeakingEditItem[]) => {
    onChangeDetailJson({
      ...detailJson,
      responses: {
        ...(detailJson.responses || {}),
        [currentQ.response_id]: {
          ...(detailJson.responses?.[currentQ.response_id] || {}),
          edits: nextEdits,
        },
      },
    });
  };

  return (
    <div className="bg-white rounded-2xl border border-zinc-200 shadow-xs flex flex-col h-full overflow-hidden">
      {/* Part-Grouped Question Navigator */}
      <div className="px-4 py-3 border-b border-zinc-200 bg-zinc-50/70 space-y-2">
        <div className="flex flex-wrap items-center gap-2">
          {groupedParts.map(([partNo, items]) => (
            <div key={partNo} className="flex flex-wrap items-center gap-1.5 pr-2 border-r border-zinc-200 last:border-r-0">
              <span className="text-[10px] font-extrabold uppercase tracking-wider text-zinc-500 px-1">
                Part {partNo}
              </span>
              {items.map(({ q, idx }) => {
                const count = annotations.filter((a) => a.response_id === q.response_id).length;
                const silent = !(q.transcript || "").trim();
                const active = activeQuestionIdx === idx;
                return (
                  <button
                    key={q.response_id}
                    type="button"
                    onClick={() => setActiveQuestionIdx(idx)}
                    title={silent ? "Không có lời thoại" : undefined}
                    className={`px-2.5 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap transition-all flex items-center gap-1.5 cursor-pointer ${
                      active
                        ? "bg-[#932120] text-white shadow-xs"
                        : silent
                          ? "bg-zinc-100 text-zinc-400 border border-zinc-200 hover:text-zinc-700"
                          : "bg-white text-zinc-700 hover:text-zinc-900 border border-zinc-200"
                    }`}
                  >
                    {silent ? <MicOff className="w-3 h-3" /> : <Mic className="w-3 h-3" />}
                    <span>Câu {q.order_no}</span>
                    {q.duration_ms > 0 && (
                      <span className={`text-[10px] font-mono ${active ? "text-white/80" : "text-zinc-400"}`}>
                        {formatMs(q.duration_ms)}
                      </span>
                    )}
                    {count > 0 && (
                      <span className={`px-1.5 py-0.2 rounded-full text-[10px] font-extrabold ${
                        active ? "bg-white text-[#932120]" : "bg-rose-100 text-[#932120]"
                      }`}>
                        {count}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 pb-24 space-y-5">
        {/* Question Prompt (supports Part 2 Cue Card Bullets) */}
        <div className="bg-zinc-50 border border-zinc-200 rounded-xl p-4 space-y-2">
          <span className="text-[11px] uppercase tracking-wider font-bold text-zinc-500">
            {currentQ.part_number ? `Part ${currentQ.part_number} · Câu hỏi ${currentQ.order_no}` : `Câu hỏi ${currentQ.order_no}`}
          </span>
          {currentQ.prompt && (
            <SpeakingPromptDisplay part={currentQ.part_number ?? 1} prompt={currentQ.prompt} compact />
          )}
        </div>

        {/* Per-question Speech Metrics Strip */}
        {availableMetrics.length > 0 && (
          <dl className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {availableMetrics.map((m) => (
              <div key={m.key} className="rounded-xl bg-zinc-50 border border-zinc-200/80 px-3 py-2">
                <dt className="text-[10px] font-semibold uppercase tracking-wide text-zinc-500">{m.label}</dt>
                <dd className="text-sm font-black text-zinc-800 tabular-nums mt-0.5">{m.format(metrics[m.key])}</dd>
              </div>
            ))}
          </dl>
        )}

        {/* Audio Player + Pin Creation */}
        <ExpertSpeakingAudioPlayer
          responseId={currentQ.response_id}
          playableSrc={playableSrc}
          audioDeleted={currentQ.audio_deleted}
          fallbackDurationMs={currentQ.duration_ms}
          questionAnnotations={qAnnotations}
          externalSeek={seekTrigger}
          externalPauseNonce={pauseNonce}
          onAddPin={(pin) => {
            onChangeAnnotations([...annotations, pin]);
            setActiveBottomTab("annotations");
          }}
        />

        {/* Annotated Transcript + Inline Text Selection */}
        <ExpertSpeakingTranscriptEditor
          responseId={currentQ.response_id}
          transcript={currentQ.transcript || ""}
          audioUrl={playableSrc}
          edits={currentEdits}
          hints={currentHints}
          textAnnotations={textAnnotations}
          onBeforePlayWord={() => setPauseNonce((n) => n + 1)}
          onCreateTextAnnotation={(ann) => {
            onChangeAnnotations([...annotations, ann]);
            setActiveBottomTab("annotations");
          }}
          onUpdateEdits={handleUpdateEdits}
        />

        {/* 2-Tab Feedback & Per-Question Analysis Editor */}
        <div className="pt-1 space-y-3">
          <div className="flex gap-1 border-b border-zinc-200">
            <button
              type="button"
              onClick={() => setActiveBottomTab("annotations")}
              className={`px-3.5 py-2 text-xs font-bold inline-flex items-center gap-1.5 border-b-2 cursor-pointer transition-colors ${
                activeBottomTab === "annotations"
                  ? "border-[#932120] text-[#932120]"
                  : "border-transparent text-zinc-500 hover:text-zinc-800"
              }`}
            >
              <MessageSquareText className="w-3.5 h-3.5" />
              Ghi chú &amp; Mốc lỗi ({qAnnotations.length})
            </button>
            <button
              type="button"
              onClick={() => setActiveBottomTab("analysis")}
              className={`px-3.5 py-2 text-xs font-bold inline-flex items-center gap-1.5 border-b-2 cursor-pointer transition-colors ${
                activeBottomTab === "analysis"
                  ? "border-[#932120] text-[#932120]"
                  : "border-transparent text-zinc-500 hover:text-zinc-800"
              }`}
            >
              <BarChart3 className="w-3.5 h-3.5" />
              Phân tích câu trả lời &amp; Bài nâng cấp
            </button>
          </div>

          {activeBottomTab === "annotations" ? (
            <ExpertSpeakingAnnotationsTab
              responseId={currentQ.response_id}
              annotations={annotations}
              onChangeAnnotations={onChangeAnnotations}
              onSeekSec={(sec) => setSeekTrigger({ sec, nonce: Date.now() })}
            />
          ) : (
            <ExpertSpeakingAnalysisTab
              partNumber={currentQ.part_number ?? 1}
              questionPrompt={currentQ.prompt || ""}
              aiAnalysis={currentQ.analysis}
              aiPartSummary={currentQ.part_summary}
              detailJson={detailJson}
              onChangeDetailJson={onChangeDetailJson}
            />
          )}
        </div>
      </div>
    </div>
  );
}
