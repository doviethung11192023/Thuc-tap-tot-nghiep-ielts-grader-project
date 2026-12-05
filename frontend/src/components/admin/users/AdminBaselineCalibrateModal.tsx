"use client";

import React, { useEffect, useState } from "react";
import { X, ShieldCheck, RefreshCw, SlidersHorizontal, RotateCcw, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { calibrateLearnerBaseline } from "@/services/users";
import { extractApiErrorMessage } from "@/lib/api-error";
import type { LearnerAnalyticsRow } from "./LearnerAnalyticsMatrix";
import { getBaselineMeta } from "@/components/learning-profile/baseline-meta";

interface AdminBaselineCalibrateModalProps {
  target: LearnerAnalyticsRow | null;
  onClose: () => void;
  onSuccess: (userId: string) => void;
}

const BANDS = [1.0, 2.0, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0];

export function AdminBaselineCalibrateModal({ target, onClose, onSuccess }: AdminBaselineCalibrateModalProps) {
  const [mode, setMode] = useState<"sync_br12" | "set_verified" | "reset_unmeasured">("sync_br12");
  const [band, setBand] = useState<number>(5.0);
  const [reason, setReason] = useState<string>("");
  const [saving, setSaving] = useState(false);

  const syncKey = target ? `${target.id}-${target.input_band}-${target.baseline_source}` : "closed";
  const [prevKey, setPrevKey] = useState(syncKey);
  if (prevKey !== syncKey) {
    setPrevKey(syncKey);
    if (target) {
      setMode(target.scored_attempts > 0 ? "sync_br12" : "set_verified");
      setBand(target.predicted_band > 0 ? target.predicted_band : target.input_band ?? 5.0);
      setReason("");
    }
  }

  useEffect(() => {
    if (!target) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [target, onClose]);

  if (!target) return null;

  const currentMeta = getBaselineMeta(target.baseline_source);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (reason.trim().length < 5) {
      toast.error("Vui lòng nhập lý do tối thiểu 5 ký tự để ghi Audit Log");
      return;
    }
    setSaving(true);
    try {
      await calibrateLearnerBaseline(target.id, {
        mode,
        ...(mode === "set_verified" ? { input_band: band } : {}),
        reason: reason.trim(),
      });
      toast.success(`Đã hiệu chỉnh Baseline cho ${target.full_name}`);
      onSuccess(target.id);
      onClose();
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, "Hiệu chỉnh Baseline thất bại"));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Hiệu chỉnh Baseline Đầu Vào Học Viên"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
    >
      <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-zinc-200 space-y-4 text-xs">
        <div className="flex items-center justify-between border-b border-zinc-100 pb-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-blue-50 text-blue-700 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-black text-zinc-900">Hiệu Chỉnh Baseline Đầu Vào</h3>
              <p className="text-zinc-500">{target.full_name} ({target.email})</p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="p-1 text-zinc-400 hover:text-zinc-700 cursor-pointer">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-3 rounded-xl bg-zinc-50 border border-zinc-200 flex items-center justify-between gap-2">
          <div>
            <span className="text-zinc-500 block">Hiện tại:</span>
            <strong className="text-sm text-zinc-900 tabular-nums">
              {target.input_band !== null && target.input_band !== undefined ? `Band ${target.input_band.toFixed(1)}` : "Chưa đo"}
            </strong>
          </div>
          <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${currentMeta.badgeClass}`}>
            {currentMeta.label}
          </span>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div className="space-y-2">
            <label className={`flex items-start gap-2.5 p-3 rounded-xl border cursor-pointer ${mode === "sync_br12" ? "border-[#932120] bg-red-50/40" : "border-zinc-200"}`}>
              <input type="radio" name="calMode" checked={mode === "sync_br12"} onChange={() => setMode("sync_br12")} className="mt-0.5 accent-[#932120]" />
              <div>
                <span className="font-bold text-zinc-900 flex items-center gap-1"><RefreshCw className="w-3.5 h-3.5 text-blue-600" /> Đồng bộ theo dữ liệu thực tế</span>
                <span className="text-[11px] text-zinc-500 block mt-0.5">Chốt đầu vào bằng kết quả các bài hợp lệ ({target.scored_attempts} bài đã chấm, Band hiện tại = {target.predicted_band.toFixed(1)}).</span>
              </div>
            </label>

            <label className={`flex items-start gap-2.5 p-3 rounded-xl border cursor-pointer ${mode === "set_verified" ? "border-[#932120] bg-red-50/40" : "border-zinc-200"}`}>
              <input type="radio" name="calMode" checked={mode === "set_verified"} onChange={() => setMode("set_verified")} className="mt-0.5 accent-[#932120]" />
              <div className="flex-1 space-y-1.5">
                <span className="font-bold text-zinc-900 flex items-center gap-1"><SlidersHorizontal className="w-3.5 h-3.5 text-[#932120]" /> Chốt Band Admin xác thực (ví dụ chứng chỉ IELTS giấy)</span>
                {mode === "set_verified" && (
                  <select value={band} onChange={(e) => setBand(parseFloat(e.target.value))} className="w-full px-3 py-1.5 rounded-lg border border-zinc-300 bg-white font-bold text-[#932120]">
                    {BANDS.map((b) => <option key={b} value={b}>Band {b.toFixed(1)}</option>)}
                  </select>
                )}
              </div>
            </label>

            <label className={`flex items-start gap-2.5 p-3 rounded-xl border cursor-pointer ${mode === "reset_unmeasured" ? "border-[#932120] bg-red-50/40" : "border-zinc-200"}`}>
              <input type="radio" name="calMode" checked={mode === "reset_unmeasured"} onChange={() => setMode("reset_unmeasured")} className="mt-0.5 accent-[#932120]" />
              <div>
                <span className="font-bold text-zinc-900 flex items-center gap-1"><RotateCcw className="w-3.5 h-3.5 text-amber-600" /> Đặt lại về Chưa đo (Mở Quick Placement)</span>
                <span className="text-[11px] text-zinc-500 block mt-0.5">Xóa đầu vào tự khai/cũ về Unmeasured để học viên làm lại Quick Placement Test.</span>
              </div>
            </label>
          </div>

          <div>
            <label className="font-bold text-zinc-800 block mb-1">Lý do hiệu chỉnh (Bắt buộc — lưu Audit Log):</label>
            <textarea
              rows={2}
              required
              minLength={5}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Ví dụ: Thay thế đầu vào tự khai 5.5 bằng chứng chỉ IELTS hoặc đồng bộ từ dữ liệu thực tế..."
              className="w-full px-3 py-2 rounded-xl border border-zinc-300 bg-white text-zinc-900 focus:outline-none focus:ring-1 focus:ring-[#932120]"
            />
          </div>

          <div className="flex justify-end gap-2 pt-2 border-t border-zinc-100">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl border border-zinc-300 font-bold text-zinc-700 hover:bg-zinc-50 cursor-pointer">Hủy</button>
            <button type="submit" disabled={saving || reason.trim().length < 5} className="inline-flex items-center gap-1.5 px-5 py-2 rounded-xl bg-[#932120] hover:bg-[#7a1a19] text-white font-bold cursor-pointer disabled:opacity-50">
              {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              <span>Xác Nhận &amp; Lưu Audit Log</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
