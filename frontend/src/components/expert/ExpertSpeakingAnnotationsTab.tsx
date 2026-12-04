"use client";

import React, { useState } from "react";
import { Clock, FileText, Pencil, Plus, Trash2, Check, X } from "lucide-react";
import type { WorkspaceAnnotation } from "@/types";

interface Props {
  responseId: string;
  annotations: WorkspaceAnnotation[];
  onChangeAnnotations: (updated: WorkspaceAnnotation[]) => void;
  onSeekSec: (sec: number) => void;
}

const formatSec = (seconds: number) => {
  if (!Number.isFinite(seconds) || seconds < 0) return "00:00";
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
};

const CATS = ["P", "FC", "LR", "GRA"] as const;
const TYPES = [
  { val: "error", label: "Lỗi cần sửa" },
  { val: "upgrade", label: "Nâng cấp" },
  { val: "strength", label: "Điểm mạnh" },
] as const;

export function ExpertSpeakingAnnotationsTab({
  responseId,
  annotations,
  onChangeAnnotations,
  onSeekSec,
}: Props) {
  const [editingGlobalIdx, setEditingGlobalIdx] = useState<number | null>(null);
  const [editCat, setEditCat] = useState("P");
  const [editType, setEditType] = useState("error");
  const [editCorrected, setEditCorrected] = useState("");
  const [editExplanation, setEditExplanation] = useState("");

  const [showGeneralForm, setShowGeneralForm] = useState(false);
  const [genCat, setGenCat] = useState<string>("FC");
  const [genType, setGenType] = useState<string>("error");
  const [genCorrected, setGenCorrected] = useState("");
  const [genExplanation, setGenExplanation] = useState("");

  const items = annotations
    .map((ann, globalIdx) => ({ ann, globalIdx }))
    .filter(({ ann }) => ann.response_id === responseId);

  const startEdit = (ann: WorkspaceAnnotation, globalIdx: number) => {
    setEditingGlobalIdx(globalIdx);
    setEditCat(ann.category || "P");
    setEditType(ann.type || "error");
    setEditCorrected(ann.corrected_text || "");
    setEditExplanation(ann.explanation || "");
  };

  const saveEdit = (globalIdx: number) => {
    const next = annotations.map((item, idx) =>
      idx === globalIdx
        ? {
            ...item,
            category: editCat,
            type: editType,
            corrected_text: editCorrected.trim() || null,
            explanation: editExplanation.trim() || item.explanation,
          }
        : item
    );
    onChangeAnnotations(next);
    setEditingGlobalIdx(null);
  };

  const handleDelete = (globalIdx: number) => {
    if (editingGlobalIdx === globalIdx) setEditingGlobalIdx(null);
    onChangeAnnotations(annotations.filter((_, idx) => idx !== globalIdx));
  };

  const handleAddGeneral = (e: React.FormEvent) => {
    e.preventDefault();
    if (!genExplanation.trim()) return;
    onChangeAnnotations([
      ...annotations,
      {
        id: `ann-gen-${Date.now()}`,
        type: genType,
        category: genCat,
        title: `Nhận xét ${genCat}`,
        original_text: "",
        corrected_text: genCorrected.trim() || null,
        explanation: genExplanation.trim(),
        response_id: responseId,
        start_ms: null,
        end_ms: null,
        start_pos: null,
        end_pos: null,
      },
    ]);
    setGenCorrected("");
    setGenExplanation("");
    setShowGeneralForm(false);
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-bold text-zinc-800">
          Các mốc lỗi &amp; nhận xét đã lưu ({items.length})
        </span>
        <button
          type="button"
          onClick={() => setShowGeneralForm((p) => !p)}
          className="px-2.5 py-1 rounded-lg bg-zinc-100 hover:bg-zinc-200 text-zinc-800 text-[11px] font-bold inline-flex items-center gap-1 cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" /> Thêm nhận xét chung
        </button>
      </div>

      {showGeneralForm && (
        <form onSubmit={handleAddGeneral} className="p-3 bg-zinc-50 border border-zinc-200 rounded-xl space-y-2.5 text-xs">
          <div className="flex flex-wrap gap-1.5 items-center">
            {CATS.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setGenCat(c)}
                className={`px-2.5 py-0.5 rounded-lg font-bold border cursor-pointer ${
                  genCat === c ? "bg-[#932120] text-white border-[#932120]" : "bg-white text-zinc-700 border-zinc-200"
                }`}
              >
                {c}
              </button>
            ))}
            <select
              value={genType}
              onChange={(e) => setGenType(e.target.value)}
              className="ml-auto px-2 py-0.5 border border-zinc-300 rounded-lg bg-white text-[11px]"
            >
              {TYPES.map((t) => <option key={t.val} value={t.val}>{t.label}</option>)}
            </select>
          </div>
          <input
            type="text"
            value={genCorrected}
            onChange={(e) => setGenCorrected(e.target.value)}
            placeholder="Gợi ý sửa / cách nói tự nhiên hơn (tuỳ chọn)..."
            className="w-full p-2 bg-white border border-zinc-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#932120]"
          />
          <textarea
            rows={2}
            required
            value={genExplanation}
            onChange={(e) => setGenExplanation(e.target.value)}
            placeholder="Nhập nhận xét cho câu trả lời này..."
            className="w-full p-2 bg-white border border-zinc-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#932120]"
          />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setShowGeneralForm(false)} className="px-3 py-1 text-zinc-600 hover:bg-zinc-200 rounded-lg cursor-pointer">
              Hủy
            </button>
            <button type="submit" className="px-3 py-1 bg-[#932120] text-white font-bold rounded-lg hover:bg-[#7a1a19] cursor-pointer">
              Lưu nhận xét
            </button>
          </div>
        </form>
      )}

      {items.length === 0 ? (
        <div className="p-4 border border-dashed border-zinc-200 rounded-xl text-center text-xs text-zinc-400">
          Chưa có nhận xét nào cho câu này. Bấm &ldquo;Ghim lỗi tại mốc này&rdquo;, bôi đen transcript, hoặc bấm &ldquo;+ Thêm nhận xét chung&rdquo;.
        </div>
      ) : (
        <div className="space-y-2">
          {items.map(({ ann, globalIdx }) => (
            <div key={ann.id || `ann-idx-${globalIdx}`} className="p-3 bg-red-50/30 border border-red-200 rounded-xl text-xs space-y-2">
              {editingGlobalIdx === globalIdx ? (
                <div className="space-y-2">
                  <div className="flex flex-wrap gap-1.5 items-center">
                    {CATS.map((c) => (
                      <button
                        key={c}
                        type="button"
                        onClick={() => setEditCat(c)}
                        className={`px-2 py-0.5 rounded font-bold border cursor-pointer ${
                          editCat === c ? "bg-[#932120] text-white border-[#932120]" : "bg-white text-zinc-700 border-zinc-200"
                        }`}
                      >
                        {c}
                      </button>
                    ))}
                    <select
                      value={editType}
                      onChange={(e) => setEditType(e.target.value)}
                      className="ml-auto px-2 py-0.5 border border-zinc-300 rounded bg-white text-[11px]"
                    >
                      {TYPES.map((t) => <option key={t.val} value={t.val}>{t.label}</option>)}
                    </select>
                  </div>
                  <input
                    type="text"
                    value={editCorrected}
                    onChange={(e) => setEditCorrected(e.target.value)}
                    placeholder="Gợi ý sửa / cách nói tự nhiên hơn..."
                    className="w-full p-2 bg-white border border-zinc-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#932120]"
                  />
                  <textarea
                    rows={2}
                    value={editExplanation}
                    onChange={(e) => setEditExplanation(e.target.value)}
                    className="w-full p-2 bg-white border border-zinc-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-[#932120]"
                  />
                  <div className="flex justify-end gap-1.5">
                    <button type="button" onClick={() => setEditingGlobalIdx(null)} className="px-2.5 py-1 rounded bg-zinc-100 text-zinc-700 inline-flex items-center gap-1 cursor-pointer">
                      <X className="w-3 h-3" /> Hủy
                    </button>
                    <button type="button" onClick={() => saveEdit(globalIdx)} className="px-2.5 py-1 rounded bg-[#932120] text-white font-bold inline-flex items-center gap-1 cursor-pointer">
                      <Check className="w-3 h-3" /> Lưu sửa
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex items-start justify-between gap-3">
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {ann.start_ms != null ? (
                        <button
                          type="button"
                          onClick={() => onSeekSec((ann.start_ms || 0) / 1000)}
                          className="px-2 py-0.5 rounded font-mono font-bold text-[11px] bg-red-100 text-[#932120] hover:bg-red-200 inline-flex items-center gap-1 cursor-pointer"
                        >
                          <Clock className="w-3 h-3" /> {formatSec((ann.start_ms || 0) / 1000)}
                        </button>
                      ) : ann.original_text ? (
                        <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-900 font-semibold inline-flex items-center gap-1">
                          <FileText className="w-3 h-3" /> “{ann.original_text}”
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded bg-zinc-100 text-zinc-700 font-semibold">Nhận xét chung</span>
                      )}
                      <span className="px-1.5 py-0.5 rounded font-bold text-[10px] bg-white text-zinc-800 border border-zinc-200">
                        {ann.category}
                      </span>
                      {ann.corrected_text && (
                        <span className="font-bold text-emerald-800">→ {ann.corrected_text}</span>
                      )}
                    </div>
                    <p className="text-zinc-700 leading-relaxed">{ann.explanation}</p>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      type="button"
                      onClick={() => startEdit(ann, globalIdx)}
                      aria-label="Sửa nhận xét"
                      className="text-zinc-400 hover:text-zinc-800 p-1 cursor-pointer"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(globalIdx)}
                      aria-label="Xóa ghim nhận xét"
                      className="text-zinc-400 hover:text-red-600 p-1 cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
