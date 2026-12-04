"use client";

import React, { useState } from "react";
import { Activity, AlertTriangle, ChevronDown, ChevronUp, ShieldAlert } from "lucide-react";
import type { SpeakingAiContext } from "@/types";

interface Props {
  context?: SpeakingAiContext | null;
}

const RELIABILITY_NOTES_VI: Record<string, string> = {
  too_few_words: "Bài nói quá ngắn",
  noisy_recording: "Bản ghi nhiều tạp âm",
  clipped_recording: "Bản ghi bị rè do âm lượng lớn",
  channels_disagree: "Âm thanh khớp kém với lời nhận dạng (do thiết bị thu hoặc phát âm chưa rõ)",
};

const METRIC_LABELS: Array<{ key: string; label: string; fmt: (v: number) => string }> = [
  { key: "words_per_minute", label: "Tốc độ nói", fmt: (v) => `${Math.round(v)} wpm` },
  { key: "articulation_rate", label: "Âm tiết/giây", fmt: (v) => v.toFixed(1) },
  { key: "pause_ratio", label: "Tỉ lệ ngắt", fmt: (v) => `${Math.round(v * 100)}%` },
  { key: "long_pause_count", label: "Ngừng dài", fmt: (v) => `${Math.round(v)} lần` },
  { key: "mean_run_syllables", label: "Độ dài cụm", fmt: (v) => `${v.toFixed(1)} âm` },
  { key: "filler_count", label: "Từ đệm", fmt: (v) => `${Math.round(v)} lần` },
  { key: "pitch_range_semitones", label: "Ngữ điệu", fmt: (v) => `${v.toFixed(1)} st` },
];

export function SpeakingAiDiagnosticsCard({ context }: Props) {
  const [open, setOpen] = useState(true);
  if (!context) return null;

  const { coverage, intelligibility, length, pronunciation, speech_metrics: sm } = context;
  const ceilingNotes = [
    coverage?.note ? { code: "BR-23 Phủ câu", note: coverage.note } : null,
    intelligibility?.note ? { code: "BR-24 Độ rõ", note: intelligibility.note } : null,
    length?.note ? { code: "BR-25 Độ dài", note: length.note } : null,
  ].filter(Boolean) as Array<{ code: string; note: string }>;

  const metricRows = sm ? METRIC_LABELS.filter((m) => sm[m.key] !== undefined) : [];
  if (ceilingNotes.length === 0 && !pronunciation && metricRows.length === 0) return null;

  const relNotes = (pronunciation?.reliability_notes || []).map((n) => RELIABILITY_NOTES_VI[n] || n);
  const misWords = pronunciation?.words_possibly_mispronounced || [];

  return (
    <div className="bg-white rounded-2xl border border-zinc-200 shadow-xs overflow-hidden mb-4">
      <button
        type="button"
        onClick={() => setOpen((p) => !p)}
        aria-expanded={open}
        className="w-full px-4 py-3 flex items-center justify-between gap-2 bg-zinc-50/80 hover:bg-zinc-100/70 transition-colors cursor-pointer"
      >
        <span className="text-xs font-bold text-zinc-900 flex items-center gap-1.5">
          <Activity className="w-4 h-4 text-[#932120]" />
          Dữ liệu AI &amp; Bẫy trần điểm (BR-23..25)
          {ceilingNotes.length > 0 && (
            <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-extrabold">
              {ceilingNotes.length} cảnh báo
            </span>
          )}
        </span>
        {open ? <ChevronUp className="w-4 h-4 text-zinc-500" /> : <ChevronDown className="w-4 h-4 text-zinc-500" />}
      </button>

      {open && (
        <div className="p-4 space-y-3.5 text-xs border-t border-zinc-200">
          {ceilingNotes.length > 0 && (
            <div className="space-y-1.5">
              {ceilingNotes.map((c) => (
                <div key={c.code} className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-950 flex items-start gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                  <div>
                    <span className="font-bold mr-1">[{c.code}]</span>
                    <span>{c.note}</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {pronunciation && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-bold text-zinc-800">Bằng chứng phát âm (Acoustic &amp; Phoneme)</span>
                {pronunciation.band != null && (
                  <span className="text-[11px] font-mono font-bold text-blue-800 bg-blue-50 px-2 py-0.5 rounded border border-blue-200">
                    P (AI): {Number(pronunciation.band).toFixed(1)}
                  </span>
                )}
              </div>

              {pronunciation.reliable === false && relNotes.length > 0 && (
                <p className="text-[11px] text-rose-800 bg-rose-50 border border-rose-200 rounded-xl px-2.5 py-2 flex items-start gap-1.5">
                  <ShieldAlert className="w-3.5 h-3.5 shrink-0 mt-0.5 text-rose-600" />
                  <span>Độ tin cậy thấp: {relNotes.join("; ")}</span>
                </p>
              )}

              <dl className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
                {pronunciation.word_confidence !== undefined && (
                  <div className="bg-zinc-50 border border-zinc-200/70 rounded-xl p-2">
                    <dd className="font-black text-zinc-900 text-xs tabular-nums">
                      {Math.round(pronunciation.word_confidence * 100)}%
                    </dd>
                    <dt className="text-[10px] text-zinc-500">Độ rõ nhận dạng</dt>
                  </div>
                )}
                {pronunciation.phoneme_accuracy !== undefined && (
                  <div className="bg-zinc-50 border border-zinc-200/70 rounded-xl p-2">
                    <dd className="font-black text-zinc-900 text-xs tabular-nums">
                      {Math.round(pronunciation.phoneme_accuracy * 100)}%
                    </dd>
                    <dt className="text-[10px] text-zinc-500">Khớp âm vị</dt>
                  </div>
                )}
                {pronunciation.final_consonant_deletions !== undefined && (
                  <div className="bg-zinc-50 border border-zinc-200/70 rounded-xl p-2">
                    <dd className="font-black text-zinc-900 text-xs tabular-nums">
                      {pronunciation.final_consonant_deletions}
                    </dd>
                    <dt className="text-[10px] text-zinc-500">Mất âm cuối</dt>
                  </div>
                )}
                {pronunciation.th_substitutions !== undefined && (
                  <div className="bg-zinc-50 border border-zinc-200/70 rounded-xl p-2">
                    <dd className="font-black text-zinc-900 text-xs tabular-nums">
                      {pronunciation.th_substitutions}
                    </dd>
                    <dt className="text-[10px] text-zinc-500">Lỗi âm /θ, ð/</dt>
                  </div>
                )}
              </dl>

              {misWords.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {misWords.slice(0, 12).map((w, idx) => (
                    <span key={`${w.word}-${idx}`} className="px-2 py-0.5 rounded-full bg-zinc-100 border border-zinc-200 text-[11px] text-zinc-700">
                      {w.word}
                      {w.occurrences && w.occurrences > 1 ? ` ×${w.occurrences}` : ""}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}

          {metricRows.length > 0 && sm && (
            <div className="space-y-1.5">
              <span className="font-bold text-zinc-800 block">Chỉ số độ trôi chảy toàn bài</span>
              <dl className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-center">
                {metricRows.map((m) => (
                  <div key={m.key} className="bg-zinc-50 border border-zinc-200/70 rounded-xl p-2">
                    <dd className="font-black text-zinc-900 text-xs tabular-nums">{m.fmt(sm[m.key])}</dd>
                    <dt className="text-[10px] text-zinc-500">{m.label}</dt>
                  </div>
                ))}
              </dl>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
