"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { X, Target, Calendar, Loader2, Save, Sparkles, ShieldCheck, Compass } from "lucide-react";
import type { GoalUpdatePayload, LearningProfileGoals } from "@/types/learning-profile";
import { getBaselineMeta } from "./baseline-meta";

interface GoalSetterModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentGoals: LearningProfileGoals;
  onSave: (payload: GoalUpdatePayload) => Promise<boolean>;
  saving: boolean;
}

const BAND_OPTIONS = [4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0];

function roundIeltsBand(v: number): number {
  const w = Math.floor(v);
  const r = v - w;
  return r < 0.25 ? w : r < 0.75 ? w + 0.5 : w + 1;
}

export function GoalSetterModal({ isOpen, onClose, currentGoals, onSave, saving }: GoalSetterModalProps) {
  const [targetOverall, setTargetOverall] = useState<number>(currentGoals.target_band || 6.5);
  const [targetL, setTargetL] = useState<number>(currentGoals.target_listening || currentGoals.target_band || 7.0);
  const [targetR, setTargetR] = useState<number>(currentGoals.target_reading || currentGoals.target_band || 7.0);
  const [targetW, setTargetW] = useState<number>(currentGoals.target_writing || 6.0);
  const [targetS, setTargetS] = useState<number>(currentGoals.target_speaking || 6.0);
  const [testDate, setTestDate] = useState<string>(currentGoals.test_date || "");

  const syncKey = `${isOpen}-${currentGoals.target_band}-${currentGoals.target_listening}-${currentGoals.target_reading}-${currentGoals.target_writing}-${currentGoals.target_speaking}-${currentGoals.test_date}`;
  const [prevKey, setPrevKey] = useState(syncKey);

  if (prevKey !== syncKey) {
    setPrevKey(syncKey);
    if (isOpen) {
      setTargetOverall(currentGoals.target_band || 6.5);
      setTargetL(currentGoals.target_listening || currentGoals.target_band || 7.0);
      setTargetR(currentGoals.target_reading || currentGoals.target_band || 7.0);
      setTargetW(currentGoals.target_writing || 6.0);
      setTargetS(currentGoals.target_speaking || 6.0);
      setTestDate(currentGoals.test_date || "");
    }
  }

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const todayIso = new Date().toISOString().slice(0, 10);
  const computedOverall = roundIeltsBand((targetL + targetR + targetW + targetS) / 4);
  const baselineMeta = getBaselineMeta(currentGoals.baseline_source);
  const canLaunchPlacement = currentGoals.placement_enabled !== false && (currentGoals.baseline_needs_calibration || currentGoals.can_retake_placement);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const success = await onSave({
      target_overall: Number(targetOverall),
      target_listening: Number(targetL),
      target_reading: Number(targetR),
      target_writing: Number(targetW),
      target_speaking: Number(targetS),
      ...(testDate ? { test_date: testDate } : {}),
    });
    if (success) onClose();
  };

  const skillTargets = [
    { label: "Listening", value: targetL, setter: setTargetL },
    { label: "Reading", value: targetR, setter: setTargetR },
    { label: "Writing", value: targetW, setter: setTargetW },
    { label: "Speaking", value: targetS, setter: setTargetS },
  ];

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="goal-modal-title"
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs animate-in fade-in duration-200"
    >
      <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl border border-zinc-200">
        <div className="flex items-center justify-between pb-3 border-b border-zinc-100">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-[#932120]/10 flex items-center justify-center text-[#932120]">
              <Target className="w-4 h-4" />
            </div>
            <div>
              <h3 id="goal-modal-title" className="text-base font-bold text-zinc-900">Thiết Lập Mục Tiêu Cá Nhân Hóa</h3>
              <p className="text-xs text-zinc-500">Điều chỉnh mục tiêu 4 kỹ năng; đầu vào được xác thực tự động từ bài làm</p>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng hộp thoại" className="text-zinc-400 hover:text-zinc-600 p-1 rounded-lg cursor-pointer">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4 text-xs">
          <div className="p-3.5 rounded-2xl bg-sky-50/70 border border-sky-200/80 space-y-2.5">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-1.5 font-bold text-zinc-800">
                <ShieldCheck className="w-4 h-4 text-sky-700 shrink-0" />
                <span>Trình độ Đầu vào (Xác thực từ dữ liệu)</span>
              </div>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${baselineMeta.badgeClass}`}>
                {baselineMeta.shortLabel}
              </span>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-xl font-black text-zinc-900 tabular-nums">
                  {currentGoals.input_band !== null ? `Band ${currentGoals.input_band.toFixed(1)}` : "Chưa đo trình độ"}
                </div>
                <p className="text-[11px] text-zinc-600">{baselineMeta.label}</p>
              </div>
              {canLaunchPlacement && (
                <Link
                  href="/learning-profile/placement"
                  onClick={onClose}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white hover:bg-zinc-50 border border-sky-300 text-sky-800 font-bold shadow-2xs transition-colors"
                >
                  <Compass className="w-3.5 h-3.5" />
                  <span>{currentGoals.baseline_needs_calibration ? "Đo đầu vào nhanh (~12p)" : "Kiểm tra lại"}</span>
                </Link>
              )}
            </div>
          </div>

          <div>
            <label className="block font-semibold text-zinc-700 mb-1">Mục tiêu Tổng (Target Overall):</label>
            <select
              value={targetOverall}
              onChange={(e) => setTargetOverall(parseFloat(e.target.value))}
              className="w-full px-3 py-2 border border-zinc-300 rounded-xl bg-white font-bold text-[#932120] focus:outline-none focus:ring-1 focus:ring-[#932120]"
            >
              {BAND_OPTIONS.map((b) => <option key={b} value={b}>Band {b.toFixed(1)}</option>)}
            </select>
          </div>

          <div className="p-3 rounded-xl bg-zinc-50 border border-zinc-200/80 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <p className="font-bold text-zinc-700">Mục tiêu chi tiết 4 kỹ năng (BR-17):</p>
              <button
                type="button"
                onClick={() => setTargetOverall(computedOverall)}
                className="inline-flex items-center gap-1 text-[11px] font-bold text-[#932120] hover:underline cursor-pointer"
              >
                <Sparkles className="w-3 h-3" /> Khớp Overall ({computedOverall.toFixed(1)})
              </button>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              {skillTargets.map((st) => (
                <div key={st.label}>
                  <label className="block text-[11px] font-semibold text-zinc-600 mb-1">{st.label}</label>
                  <select
                    value={st.value}
                    onChange={(e) => st.setter(parseFloat(e.target.value))}
                    className="w-full px-2.5 py-1.5 border border-zinc-300 rounded-lg bg-white font-bold text-zinc-800 focus:outline-none focus:ring-1 focus:ring-[#2563eb]"
                  >
                    {BAND_OPTIONS.map((b) => <option key={b} value={b}>{b.toFixed(1)}</option>)}
                  </select>
                </div>
              ))}
            </div>
          </div>

          <div>
            <label className="font-semibold text-zinc-700 mb-1 flex items-center gap-1.5">
              <Calendar className="w-3.5 h-3.5 text-zinc-500" /> Ngày dự kiến thi thực tế:
            </label>
            <input
              type="date"
              min={todayIso}
              value={testDate}
              onChange={(e) => setTestDate(e.target.value)}
              className="w-full px-3 py-2 border border-zinc-300 rounded-xl bg-white text-zinc-800 focus:outline-none focus:ring-1 focus:ring-[#932120]"
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-3 border-t border-zinc-100">
            <button type="button" onClick={onClose} className="px-4 py-2 border border-zinc-300 rounded-xl font-bold text-zinc-700 hover:bg-zinc-50 cursor-pointer">Hủy</button>
            <button type="submit" disabled={saving} className="px-5 py-2 bg-[#932120] text-white rounded-xl font-bold hover:bg-[#7a1a19] disabled:opacity-50 transition-colors flex items-center gap-1.5 shadow-xs cursor-pointer">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
              <span>Lưu Mục Tiêu</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
