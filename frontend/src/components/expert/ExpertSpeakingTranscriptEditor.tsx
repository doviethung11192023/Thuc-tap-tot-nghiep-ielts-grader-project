"use client";

import React, { useMemo, useRef, useState } from "react";
import { ChevronDown, ChevronUp, Edit3, Trash2, Volume2 } from "lucide-react";
import type {
  SpeakingEditItem,
  SpeakingPronunciationHintItem,
  WorkspaceAnnotation,
} from "@/types";
import { EDIT_KIND_LABELS } from "@/components/exam/speaking/speaking-feedback-types";

interface Props {
  responseId: string;
  transcript: string;
  audioUrl: string | null;
  edits: SpeakingEditItem[];
  hints: SpeakingPronunciationHintItem[];
  textAnnotations: WorkspaceAnnotation[];
  onBeforePlayWord?: () => void;
  onCreateTextAnnotation: (ann: WorkspaceAnnotation) => void;
  onUpdateEdits?: (nextEdits: SpeakingEditItem[]) => void;
}

interface Segment {
  start: number;
  end: number;
  editIdx: number | null;
  hint: SpeakingPronunciationHintItem | null;
  annCat: string | null;
}

function buildSegments(
  text: string,
  edits: SpeakingEditItem[],
  hints: SpeakingPronunciationHintItem[],
  textAnns: WorkspaceAnnotation[]
): Segment[] {
  const cuts = new Set([0, text.length]);
  edits.forEach((e) => { cuts.add(e.start); cuts.add(e.end); });
  hints.forEach((h) => { cuts.add(h.start); cuts.add(h.end); });
  textAnns.forEach((a) => {
    if (a.start_pos != null && a.end_pos != null) {
      cuts.add(a.start_pos);
      cuts.add(a.end_pos);
    }
  });
  const pts = [...cuts].filter((p) => p >= 0 && p <= text.length).sort((a, b) => a - b);
  const res: Segment[] = [];
  for (let i = 0; i < pts.length - 1; i += 1) {
    const [start, end] = [pts[i], pts[i + 1]];
    const editIdx = edits.findIndex((e) => e.start < e.end && e.start <= start && end <= e.end);
    const hint = hints.find((h) => h.start <= start && end <= h.end) ?? null;
    const ann = textAnns.find(
      (a) => a.start_pos != null && a.end_pos != null && a.start_pos < a.end_pos && a.start_pos <= start && end <= a.end_pos
    );
    res.push({ start, end, editIdx: editIdx >= 0 ? editIdx : null, hint, annCat: ann?.category ?? null });
  }
  return res;
}

const CAT_BADGE: Record<string, string> = {
  FC: "bg-blue-100 text-blue-900 border-b-2 border-blue-500",
  LR: "bg-amber-100 text-amber-900 border-b-2 border-amber-500",
  GRA: "bg-emerald-100 text-emerald-900 border-b-2 border-emerald-500",
  P: "bg-rose-100 text-rose-900 border-b-2 border-rose-500",
};

export function ExpertSpeakingTranscriptEditor({
  responseId,
  transcript,
  audioUrl,
  edits,
  hints,
  textAnnotations,
  onBeforePlayWord,
  onCreateTextAnnotation,
  onUpdateEdits,
}: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const wordAudioRef = useRef<HTMLAudioElement | null>(null);
  const stopTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const [selectedEditIdx, setSelectedEditIdx] = useState<number | null>(null);
  const [showEditsPanel, setShowEditsPanel] = useState(edits.length > 0);
  const [selRange, setSelRange] = useState<{ start: number; end: number; text: string } | null>(null);
  const [selCat, setSelCat] = useState<"FC" | "LR" | "GRA" | "P">("LR");
  const [selCorrected, setSelCorrected] = useState("");
  const [selExplanation, setSelExplanation] = useState("");

  const pieces = useMemo(
    () => buildSegments(transcript, edits, hints, textAnnotations),
    [transcript, edits, hints, textAnnotations]
  );

  const playWord = (hint: SpeakingPronunciationHintItem) => {
    const audio = wordAudioRef.current;
    if (!audio || !audioUrl) return;
    onBeforePlayWord?.();
    if (stopTimer.current) clearTimeout(stopTimer.current);
    audio.currentTime = Math.max(0, hint.start_sec - 0.05);
    void audio.play().catch(() => {});
    stopTimer.current = setTimeout(() => audio.pause(), Math.max(250, (hint.end_sec - hint.start_sec) * 1000 + 180));
  };

  const handleMouseUp = () => {
    if (!transcript) return;
    const sel = window.getSelection();
    if (!sel || sel.isCollapsed || sel.rangeCount === 0) return;
    const range = sel.getRangeAt(0);
    if (!containerRef.current?.contains(range.commonAncestorContainer)) return;

    const findOffset = (node: Node | null, offset: number): number | null => {
      let cur: Node | null = node;
      while (cur && cur !== containerRef.current) {
        if (cur instanceof HTMLElement && cur.dataset.tStart != null) {
          return Number(cur.dataset.tStart) + offset;
        }
        cur = cur.parentNode;
      }
      return null;
    };

    const rawText = sel.toString().trim();
    if (rawText.length < 2) return;
    let start = findOffset(range.startContainer, range.startOffset);
    let end = findOffset(range.endContainer, range.endOffset);
    if (start == null || end == null || start >= end) {
      const idx = transcript.indexOf(rawText);
      if (idx < 0) return;
      start = idx;
      end = idx + rawText.length;
    }
    const cleanText = transcript.slice(start, end).trim();
    if (cleanText.length < 2) return;
    setSelRange({ start, end, text: cleanText });
    setSelCorrected("");
    setSelExplanation("");
  };

  const handleSaveTextSelection = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selRange) return;
    onCreateTextAnnotation({
      id: `ann-txt-${Date.now()}`,
      type: "error",
      category: selCat,
      title: `${selCat}: "${selRange.text.slice(0, 32)}"`,
      original_text: selRange.text,
      corrected_text: selCorrected.trim() || null,
      explanation: selExplanation.trim() || `Ghi chú ${selCat} trên transcript`,
      response_id: responseId,
      start_pos: selRange.start,
      end_pos: selRange.end,
      start_ms: null,
      end_ms: null,
    });
    setSelRange(null);
    window.getSelection()?.removeAllRanges();
  };

  if (!transcript) {
    return (
      <div className="p-4 bg-zinc-50 border border-zinc-200 rounded-xl text-xs italic text-zinc-400">
        Không có văn bản phiên âm (câu trả lời im lặng hoặc chưa nhận diện được giọng nói).
      </div>
    );
  }

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-bold text-zinc-800">
          Bản phiên âm (bôi đen chữ để ghi chú, hoặc bấm vào lỗi đánh số của AI):
        </span>
        {hints.length > 0 && (
          <span className="text-[11px] text-amber-700 inline-flex items-center gap-1">
            <Volume2 className="w-3 h-3" /> Chữ chấm vàng: bấm nghe lại từ
          </span>
        )}
      </div>

      <div
        ref={containerRef}
        onMouseUp={handleMouseUp}
        className="p-4 bg-zinc-50 border border-zinc-200 rounded-xl text-xs sm:text-[13px] leading-loose text-zinc-800 select-text"
      >
        {pieces.map((p, i) => {
          const segText = transcript.slice(p.start, p.end);
          const gapsHere = edits
            .map((e, idx) => ({ e, idx }))
            .filter(({ e }) => e.start === e.end && e.start === p.start);
          const isLastOfEdit = p.editIdx !== null && edits[p.editIdx].end === p.end;
          return (
            <React.Fragment key={`${p.start}-${i}`}>
              {gapsHere.map(({ idx }) => (
                <button
                  key={`gap-${idx}`}
                  type="button"
                  onClick={() => { setSelectedEditIdx(selectedEditIdx === idx ? null : idx); setShowEditsPanel(true); }}
                  className={`mx-0.5 px-1 rounded text-red-600 font-bold border-b-2 border-red-500 cursor-pointer ${
                    selectedEditIdx === idx ? "bg-red-100" : ""
                  }`}
                >
                  [...]<sup>{idx + 1}</sup>
                </button>
              ))}
              {p.editIdx !== null ? (
                <button
                  type="button"
                  data-t-start={p.start}
                  data-t-end={p.end}
                  onClick={() => { setSelectedEditIdx(selectedEditIdx === p.editIdx ? null : p.editIdx); setShowEditsPanel(true); }}
                  className={`text-red-700 underline decoration-red-500 decoration-2 underline-offset-4 cursor-pointer ${
                    selectedEditIdx === p.editIdx ? "bg-red-100 rounded px-0.5" : ""
                  }`}
                >
                  {segText}{isLastOfEdit && <sup className="font-bold">{p.editIdx + 1}</sup>}
                </button>
              ) : p.hint ? (
                <button
                  type="button"
                  data-t-start={p.start}
                  data-t-end={p.end}
                  onClick={() => playWord(p.hint!)}
                  disabled={!audioUrl}
                  title={audioUrl ? "Nghe lại từ này trong bản ghi" : "Audio không khả dụng"}
                  className="text-amber-700 underline decoration-dotted decoration-amber-500 underline-offset-4 cursor-pointer disabled:cursor-default"
                >
                  {segText}
                </button>
              ) : (
                <span
                  data-t-start={p.start}
                  data-t-end={p.end}
                  className={p.annCat ? `${CAT_BADGE[p.annCat] || "bg-rose-100"} px-0.5 rounded-sm` : undefined}
                >
                  {segText}
                </span>
              )}
            </React.Fragment>
          );
        })}
        {edits.map((e, idx) =>
          e.start === e.end && e.start === transcript.length ? (
            <button
              key={`gap-end-${idx}`}
              type="button"
              onClick={() => { setSelectedEditIdx(selectedEditIdx === idx ? null : idx); setShowEditsPanel(true); }}
              className="mx-0.5 px-1 rounded text-red-600 font-bold border-b-2 border-red-500 cursor-pointer"
            >
              [...]<sup>{idx + 1}</sup>
            </button>
          ) : null
        )}
      </div>

      {audioUrl && hints.length > 0 && <audio ref={wordAudioRef} src={audioUrl} preload="metadata" className="hidden" />}

      {selRange && (
        <form onSubmit={handleSaveTextSelection} className="p-3 bg-blue-50/70 border border-blue-200 rounded-xl space-y-2.5 text-xs">
          <div className="flex items-center justify-between gap-2">
            <span className="font-bold text-blue-950 inline-flex items-center gap-1.5">
              <Edit3 className="w-3.5 h-3.5 text-blue-700" />
              Ghi chú đoạn văn: <em className="font-semibold">“{selRange.text}”</em>
            </span>
            <button type="button" onClick={() => setSelRange(null)} className="text-zinc-500 hover:text-zinc-800 cursor-pointer">
              Hủy
            </button>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {(["FC", "LR", "GRA", "P"] as const).map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setSelCat(cat)}
                className={`px-2.5 py-0.5 rounded-lg font-bold border cursor-pointer ${
                  selCat === cat ? "bg-[#932120] text-white border-[#932120]" : "bg-white text-zinc-700 border-zinc-200"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
          <input
            type="text"
            value={selCorrected}
            onChange={(e) => setSelCorrected(e.target.value)}
            placeholder="Cách diễn đạt đúng hơn (tuỳ chọn)..."
            className="w-full p-2 bg-white border border-zinc-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#932120]"
          />
          <div className="flex gap-2">
            <input
              type="text"
              required
              value={selExplanation}
              onChange={(e) => setSelExplanation(e.target.value)}
              placeholder="Nhận xét chi tiết cho học viên..."
              className="flex-1 p-2 bg-white border border-zinc-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#932120]"
            />
            <button type="submit" className="px-3.5 py-1.5 bg-[#932120] text-white font-bold rounded-lg hover:bg-[#7a1a19] cursor-pointer">
              Ghim chữ
            </button>
          </div>
        </form>
      )}

      {edits.length > 0 && (
        <div className="border border-zinc-200 rounded-xl overflow-hidden bg-white">
          <button
            type="button"
            onClick={() => setShowEditsPanel((p) => !p)}
            className="w-full px-3.5 py-2 flex items-center justify-between text-xs font-bold text-zinc-700 bg-zinc-50 hover:bg-zinc-100 cursor-pointer"
          >
            <span>Lỗi AI đánh dấu trên transcript ({edits.length})</span>
            {showEditsPanel ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
          {showEditsPanel && (
            <ul className="divide-y divide-zinc-100 max-h-48 overflow-y-auto">
              {edits.map((ed, idx) => (
                <li
                  key={`${ed.start}-${ed.end}-${idx}`}
                  className={`px-3.5 py-2 text-xs flex items-start justify-between gap-2 ${
                    selectedEditIdx === idx ? "bg-red-50/70" : ""
                  }`}
                >
                  <div className="space-y-0.5 min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-bold text-[#932120]">#{idx + 1}</span>
                      <span className="px-1.5 py-0.5 rounded bg-zinc-100 text-[10px] font-bold text-zinc-700">
                        {ed.criterion}
                      </span>
                      <span className="text-zinc-600">{EDIT_KIND_LABELS[ed.kind] ?? ed.kind}:</span>
                      {ed.original && <s className="text-red-600">{ed.original}</s>}
                      {ed.original && ed.corrected && <span>→</span>}
                      {ed.corrected && <span className="text-emerald-700 font-semibold">{ed.corrected}</span>}
                    </div>
                    {ed.explanation && <p className="text-zinc-600 leading-relaxed">{ed.explanation}</p>}
                  </div>
                  {onUpdateEdits && (
                    <button
                      type="button"
                      onClick={() => onUpdateEdits(edits.filter((_, i) => i !== idx))}
                      title="Xóa gợi ý lỗi này khỏi kết quả trả học viên"
                      className="text-zinc-400 hover:text-red-600 p-1 shrink-0 cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
