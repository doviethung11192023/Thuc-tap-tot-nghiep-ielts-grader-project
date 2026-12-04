"use client";

import React from "react";
import { Plus, RotateCcw, Trash2 } from "lucide-react";
import type { SpeakingDetailJson, SpeakingQuestionAnalysis } from "@/types";

interface Props {
  partNumber: number;
  questionPrompt: string;
  aiAnalysis?: SpeakingQuestionAnalysis | null;
  aiPartSummary?: string | null;
  detailJson: SpeakingDetailJson;
  onChangeDetailJson: (updated: SpeakingDetailJson) => void;
}

const normQ = (q?: string | null) => (q || "").toLowerCase().replace(/\s+/g, " ").trim();

export function ExpertSpeakingAnalysisTab({
  partNumber,
  questionPrompt,
  aiAnalysis,
  aiPartSummary,
  detailJson,
  onChangeDetailJson,
}: Props) {
  const partKey = `part${partNumber}`;
  const partOverride = detailJson.parts?.[partKey];
  const answers = partOverride?.answers ?? [];
  const targetNorm = normQ(questionPrompt);
  const existingIdx = answers.findIndex((a) => normQ(a.question) === targetNorm);
  const current: SpeakingQuestionAnalysis = existingIdx >= 0
    ? { ...aiAnalysis, ...answers[existingIdx], question: questionPrompt }
    : { ...(aiAnalysis || { question: questionPrompt }), question: questionPrompt };
  const partSummary = partOverride?.part_summary ?? aiPartSummary ?? "";

  const updateAnswer = (patch: Partial<SpeakingQuestionAnalysis>) => {
    const nextAns: SpeakingQuestionAnalysis = { ...current, ...patch, question: questionPrompt };
    const nextList = [...answers];
    if (existingIdx >= 0) nextList[existingIdx] = nextAns;
    else nextList.push(nextAns);

    onChangeDetailJson({
      ...detailJson,
      parts: {
        ...(detailJson.parts || {}),
        [partKey]: { ...partOverride, part: partKey, answers: nextList },
      },
    });
  };

  const updatePartSummary = (summary: string) => {
    onChangeDetailJson({
      ...detailJson,
      parts: {
        ...(detailJson.parts || {}),
        [partKey]: { ...partOverride, part: partKey, part_summary: summary, answers },
      },
    });
  };

  const resetQuestionToAi = () => {
    if (existingIdx < 0) return;
    const nextList = answers.filter((_, idx) => idx !== existingIdx);
    onChangeDetailJson({
      ...detailJson,
      parts: {
        ...(detailJson.parts || {}),
        [partKey]: { ...partOverride, part: partKey, answers: nextList },
      },
    });
  };

  const strengths = current.strengths ?? [];
  const issues = current.issues ?? [];
  const usefulLanguage = current.useful_language ?? [];

  return (
    <div className="space-y-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-bold text-zinc-800">
          Phân tích chi tiết câu trả lời (hiển thị cho học viên)
        </span>
        {aiAnalysis && existingIdx >= 0 && (
          <button
            type="button"
            onClick={resetQuestionToAi}
            className="text-[11px] font-semibold text-zinc-600 hover:text-[#932120] inline-flex items-center gap-1 cursor-pointer"
          >
            <RotateCcw className="w-3 h-3" /> Khôi phục gợi ý AI
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <label className="space-y-1">
          <span className="font-bold text-zinc-700 block">Mức độ bám sát câu hỏi (Relevance):</span>
          <select
            value={current.relevance || ""}
            onChange={(e) => updateAnswer({ relevance: e.target.value })}
            className="w-full p-2 border border-zinc-300 rounded-lg bg-white"
          >
            <option value="">-- Chọn mức độ --</option>
            <option value="full">Đầy đủ (Full)</option>
            <option value="partial">Một phần (Partial)</option>
            <option value="off_topic">Lạc đề (Off-topic)</option>
          </select>
        </label>
        <label className="space-y-1">
          <span className="font-bold text-zinc-700 block">Độ triển khai ý (Development):</span>
          <select
            value={current.development || ""}
            onChange={(e) => updateAnswer({ development: e.target.value })}
            className="w-full p-2 border border-zinc-300 rounded-lg bg-white"
          >
            <option value="">-- Chọn mức độ --</option>
            <option value="well_developed">Triển khai tốt (Well developed)</option>
            <option value="adequate">Đạt yêu cầu (Adequate)</option>
            <option value="limited">Còn ngắn (Limited)</option>
            <option value="undeveloped">Chưa phát triển (Undeveloped)</option>
          </select>
        </label>
      </div>

      {/* Điểm tốt */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <span className="font-bold text-emerald-800">Điểm tốt ({strengths.length})</span>
          <button
            type="button"
            onClick={() => updateAnswer({ strengths: [...strengths, { point: "", evidence: "" }] })}
            className="text-[11px] font-bold text-emerald-700 hover:underline inline-flex items-center gap-0.5 cursor-pointer"
          >
            <Plus className="w-3 h-3" /> Thêm điểm tốt
          </button>
        </div>
        {strengths.map((st, idx) => (
          <div key={idx} className="grid grid-cols-1 sm:grid-cols-12 gap-1.5 items-center bg-emerald-50/40 p-2 rounded-lg border border-emerald-200">
            <input
              type="text"
              value={st.point}
              onChange={(e) => updateAnswer({ strengths: strengths.map((x, i) => (i === idx ? { ...x, point: e.target.value } : x)) })}
              placeholder="Điểm mạnh..."
              className="sm:col-span-6 p-1.5 bg-white border border-zinc-300 rounded"
            />
            <input
              type="text"
              value={st.evidence}
              onChange={(e) => updateAnswer({ strengths: strengths.map((x, i) => (i === idx ? { ...x, evidence: e.target.value } : x)) })}
              placeholder="Dẫn chứng trong bài nói..."
              className="sm:col-span-5 p-1.5 bg-white border border-zinc-300 rounded"
            />
            <button
              type="button"
              onClick={() => updateAnswer({ strengths: strengths.filter((_, i) => i !== idx) })}
              className="sm:col-span-1 text-zinc-400 hover:text-red-600 p-1 justify-self-center cursor-pointer"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
      </div>

      {/* Điểm cần cải thiện */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between">
          <span className="font-bold text-amber-800">Cần cải thiện ({issues.length})</span>
          <button
            type="button"
            onClick={() => updateAnswer({ issues: [...issues, { point: "", evidence: "", recommendation: "" }] })}
            className="text-[11px] font-bold text-amber-700 hover:underline inline-flex items-center gap-0.5 cursor-pointer"
          >
            <Plus className="w-3 h-3" /> Thêm vấn đề
          </button>
        </div>
        {issues.map((isItem, idx) => (
          <div key={idx} className="p-2 rounded-lg border border-amber-200 bg-amber-50/40 space-y-1.5">
            <div className="flex gap-1.5 items-center">
              <input
                type="text"
                value={isItem.point}
                onChange={(e) => updateAnswer({ issues: issues.map((x, i) => (i === idx ? { ...x, point: e.target.value } : x)) })}
                placeholder="Vấn đề cần cải thiện..."
                className="flex-1 p-1.5 bg-white border border-zinc-300 rounded font-medium"
              />
              <button
                type="button"
                onClick={() => updateAnswer({ issues: issues.filter((_, i) => i !== idx) })}
                className="text-zinc-400 hover:text-red-600 p-1 cursor-pointer"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
            <input
              type="text"
              value={isItem.recommendation || ""}
              onChange={(e) => updateAnswer({ issues: issues.map((x, i) => (i === idx ? { ...x, recommendation: e.target.value } : x)) })}
              placeholder="Khuyến nghị cách khắc phục..."
              className="w-full p-1.5 bg-white border border-zinc-300 rounded"
            />
          </div>
        ))}
      </div>

      <label className="space-y-1 block">
        <span className="font-bold text-zinc-700 block">Cụm từ nên dùng (mỗi cụm 1 dòng):</span>
        <textarea
          rows={3}
          value={usefulLanguage.join("\n")}
          onChange={(e) => updateAnswer({ useful_language: e.target.value.split("\n").map((s) => s.trim()).filter(Boolean) })}
          placeholder="I really enjoy sharing..."
          className="w-full p-2 border border-zinc-300 rounded-lg bg-white"
        />
      </label>

      <label className="space-y-1 block">
        <span className="font-bold text-zinc-700 block">Câu trả lời nâng cấp mẫu (Band 8+):</span>
        <textarea
          rows={3}
          value={current.upgraded_answer || ""}
          onChange={(e) => updateAnswer({ upgraded_answer: e.target.value })}
          placeholder="Nhập câu trả lời mẫu nâng cấp cho thí sinh..."
          className="w-full p-2 border border-zinc-300 rounded-lg bg-white leading-relaxed"
        />
      </label>

      <label className="space-y-1 block">
        <span className="font-bold text-zinc-700 block">Nhận xét tổng quát Part {partNumber}:</span>
        <textarea
          rows={2}
          value={partSummary}
          onChange={(e) => updatePartSummary(e.target.value)}
          placeholder={`Tổng kết màn thể hiện ở Part ${partNumber}...`}
          className="w-full p-2 border border-zinc-300 rounded-lg bg-white leading-relaxed"
        />
      </label>
    </div>
  );
}
