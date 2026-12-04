"use client";

import React, { useEffect, useState } from "react";
import { X, SlidersHorizontal, Loader2, CheckCircle2, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { applyDifficultySuggestions, getDifficultySuggestions, type DifficultySuggestionItem, type DifficultySuggestionsResponse } from "@/services/admin-content";
import { extractApiErrorMessage } from "@/lib/api-error";

interface TestDifficultyCalibratorModalProps {
  isOpen: boolean;
  onClose: () => void;
  onApplied: () => void;
}

export function TestDifficultyCalibratorModal({ isOpen, onClose, onApplied }: TestDifficultyCalibratorModalProps) {
  const [data, setData] = useState<DifficultySuggestionsResponse | null>(null);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [onlyNeedsChange, setOnlyNeedsChange] = useState(false);
  const [loading, setLoading] = useState(false);
  const [applying, setApplying] = useState(false);

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await getDifficultySuggestions();
      setData(res);
      setSelectedIds(new Set(res.items.filter((i) => i.needs_change).map((i) => i.id)));
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, "Không thể phân tích độ khó Rasch 1PL"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) loadData();
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const visibleItems: DifficultySuggestionItem[] = (data?.items || []).filter((i) => !onlyNeedsChange || i.needs_change);
  const selectableItems = visibleItems.filter((i) => i.signal_source !== "insufficient_data");

  const toggleOne = (id: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleApply = async () => {
    const updates = (data?.items || [])
      .filter((i) => selectedIds.has(i.id))
      .map((i) => ({ test_id: i.id, difficulty: i.suggested_difficulty }));
    if (updates.length === 0) return;
    setApplying(true);
    try {
      const res = await applyDifficultySuggestions(updates);
      toast.success(`Đã hiệu chỉnh độ khó cho ${res.updated_count} bài thi!`);
      onApplied();
      onClose();
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, "Hiệu chỉnh độ khó thất bại"));
    } finally {
      setApplying(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Hiệu chỉnh độ khó Rasch 1PL"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 p-3 sm:p-5 backdrop-blur-xs"
    >
      <div className="bg-white rounded-3xl max-w-5xl w-full max-h-[90vh] flex flex-col shadow-2xl border border-zinc-200 overflow-hidden">
        <div className="px-6 py-4 bg-zinc-50 border-b border-zinc-200 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#932120]/10 text-[#932120] flex items-center justify-center">
              <SlidersHorizontal className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base sm:text-lg font-black text-zinc-900">Hiệu Chỉnh Độ Khó Đề Thi (Rasch 1PL &amp; Band Thực Nghiệm)</h3>
              <p className="text-xs text-zinc-500">Tự động phân tích logit độ khó từ dữ liệu câu trả lời thật để cân bằng Easy / Medium / Hard cho ZPD Matching.</p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="p-2 rounded-xl hover:bg-zinc-200 text-zinc-500 cursor-pointer">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 overflow-y-auto flex-1 space-y-4 text-xs">
          {loading || !data ? (
            <div className="py-20 flex flex-col items-center justify-center gap-2 text-zinc-500">
              <Loader2 className="w-7 h-7 animate-spin text-[#932120]" />
              <span>Đang tính toán tham số Rasch b_q trên kho bài thi...</span>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
                <div className="p-3 rounded-2xl bg-zinc-50 border border-zinc-200 text-center">
                  <div className="text-[11px] font-bold text-zinc-500">Tổng đã xuất bản</div>
                  <div className="text-lg font-black text-zinc-900 tabular-nums">{data.summary.total_published}</div>
                </div>
                <div className="p-3 rounded-2xl bg-emerald-50 border border-emerald-200 text-center">
                  <div className="text-[11px] font-bold text-emerald-700">Dễ (Easy)</div>
                  <div className="text-lg font-black text-emerald-800 tabular-nums">{data.summary.easy_count}</div>
                </div>
                <div className="p-3 rounded-2xl bg-amber-50 border border-amber-200 text-center">
                  <div className="text-[11px] font-bold text-amber-700">Vừa (Medium)</div>
                  <div className="text-lg font-black text-amber-800 tabular-nums">{data.summary.medium_count}</div>
                </div>
                <div className="p-3 rounded-2xl bg-rose-50 border border-rose-200 text-center">
                  <div className="text-[11px] font-bold text-rose-700">Khó (Hard)</div>
                  <div className="text-lg font-black text-[#932120] tabular-nums">{data.summary.hard_count}</div>
                </div>
                <div className="p-3 rounded-2xl bg-sky-50 border border-sky-200 text-center">
                  <div className="text-[11px] font-bold text-sky-700">Đề xuất đổi</div>
                  <div className="text-lg font-black text-sky-800 tabular-nums">{data.summary.needs_change_count}</div>
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="inline-flex items-center gap-2 font-semibold text-zinc-700 cursor-pointer">
                  <input type="checkbox" checked={onlyNeedsChange} onChange={(e) => setOnlyNeedsChange(e.target.checked)} className="w-4 h-4 accent-[#932120]" />
                  <span>Chỉ hiện đề có đề xuất thay đổi ({data.summary.needs_change_count})</span>
                </label>
                <span className="text-[11px] text-zinc-500">Đã chọn {selectedIds.size}/{selectableItems.length} đề có đủ mẫu thống kê</span>
              </div>

              <div className="overflow-x-auto border border-zinc-200 rounded-2xl">
                <table className="w-full text-left">
                  <thead className="bg-zinc-50 text-[11px] font-bold uppercase text-zinc-500 border-b border-zinc-200">
                    <tr>
                      <th className="py-2.5 px-3 w-8">#</th>
                      <th className="py-2.5 px-3">Đề thi</th>
                      <th className="py-2.5 px-3">Kỹ năng</th>
                      <th className="py-2.5 px-3">Tín hiệu đo</th>
                      <th className="py-2.5 px-3">Hiện tại</th>
                      <th className="py-2.5 px-3">Gợi ý IRT</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-100">
                    {visibleItems.map((item) => {
                      const disabled = item.signal_source === "insufficient_data";
                      return (
                        <tr key={item.id} className={item.needs_change ? "bg-amber-50/35" : ""}>
                          <td className="py-2.5 px-3">
                            <input
                              type="checkbox"
                              disabled={disabled}
                              checked={selectedIds.has(item.id)}
                              onChange={() => toggleOne(item.id)}
                              className="w-4 h-4 accent-[#932120] cursor-pointer disabled:opacity-35"
                            />
                          </td>
                          <td className="py-2.5 px-3 font-bold text-zinc-900 max-w-[260px] truncate">{item.title}</td>
                          <td className="py-2.5 px-3 uppercase font-bold text-[#932120]">{item.skill}</td>
                          <td className="py-2.5 px-3 text-zinc-600 tabular-nums">
                            {item.signal_source === "rasch_irt"
                              ? `Rasch b=${item.avg_rasch_b?.toFixed(2)} (${item.sample_size} lượt trả lời)`
                              : item.signal_source === "attempt_band_empirical"
                              ? `TB Band=${item.avg_attempt_band?.toFixed(1)} (${item.sample_size} bài)`
                              : `Chưa đủ mẫu (${item.sample_size})`}
                          </td>
                          <td className="py-2.5 px-3 uppercase font-semibold">{item.current_difficulty}</td>
                          <td className="py-2.5 px-3 uppercase font-black">
                            {item.needs_change ? (
                              <span className="inline-flex items-center gap-1 text-[#932120]"><Sparkles className="w-3 h-3" /> {item.suggested_difficulty}</span>
                            ) : (
                              <span className="text-zinc-500">{item.suggested_difficulty}</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>

        <div className="px-6 py-4 bg-zinc-50 border-t border-zinc-200 flex items-center justify-end gap-2.5">
          <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl border border-zinc-300 text-xs font-bold text-zinc-700 hover:bg-white cursor-pointer">
            Đóng
          </button>
          <button
            type="button"
            disabled={applying || selectedIds.size === 0}
            onClick={handleApply}
            className="inline-flex items-center gap-1.5 px-5 py-2 rounded-xl bg-[#932120] hover:bg-[#7a1a19] text-white text-xs font-bold shadow-xs cursor-pointer disabled:opacity-50"
          >
            {applying ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
            <span>Áp dụng ({selectedIds.size}) đề</span>
          </button>
        </div>
      </div>
    </div>
  );
}
