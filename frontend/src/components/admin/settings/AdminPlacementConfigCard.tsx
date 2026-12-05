"use client";

import React, { useState } from "react";
import { Compass, Loader2, RotateCcw, Save } from "lucide-react";
import type { SystemSetting } from "@/types/exam";
import type { PlacementConfig } from "@/types/learning-profile";

interface Props {
  settings: SystemSetting[];
  savingKey: string | null;
  onSave: (key: string, value: Record<string, unknown>) => Promise<void>;
}

const PLACEMENT_DEFAULTS: PlacementConfig = {
  enabled: true,
  retake_cooldown_days: 30,
  listening_questions_target: 10,
  reading_questions_target: 13,
  min_answered_ratio: 0.5,
  duration_minutes: 12,
  auto_lock_first_valid_attempt: true,
};

const NUM_FIELDS: Array<{
  key: "retake_cooldown_days" | "listening_questions_target" | "reading_questions_target" | "duration_minutes" | "min_answered_ratio";
  label: string;
  min: number;
  max: number;
  step?: number;
}> = [
  { key: "duration_minutes", label: "Thời lượng tối đa (phút)", min: 5, max: 30 },
  { key: "listening_questions_target", label: "Số câu mục tiêu Listening", min: 5, max: 20 },
  { key: "reading_questions_target", label: "Số câu mục tiêu Reading", min: 5, max: 20 },
  { key: "retake_cooldown_days", label: "Chu kỳ cho phép làm lại (ngày)", min: 1, max: 365 },
  { key: "min_answered_ratio", label: "Tỷ lệ tối thiểu phải trả lời", min: 0.2, max: 1.0, step: 0.1 },
];

export function AdminPlacementConfigCard({ settings, savingKey, onSave }: Props) {
  const existing = settings.find((s) => s.key === "placement_config")?.value as Partial<PlacementConfig> | undefined;
  const mergeStored = (): PlacementConfig => ({ ...PLACEMENT_DEFAULTS, ...(existing || {}) });

  const [form, setForm] = useState<PlacementConfig>(mergeStored);
  const sig = JSON.stringify(existing || {});
  const [prevSig, setPrevSig] = useState(sig);
  if (prevSig !== sig) {
    setPrevSig(sig);
    setForm(mergeStored());
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await onSave("placement_config", form as unknown as Record<string, unknown>);
  };

  return (
    <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-zinc-200 p-6 shadow-xs space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-zinc-100 pb-4">
        <div className="flex items-start gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-sky-50 text-sky-700 flex items-center justify-center shrink-0">
            <Compass className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-black text-zinc-900">Cấu Hình Kiểm Tra Đầu Vào (Quick Placement &amp; Verified Baseline)</h2>
            <p className="text-xs text-zinc-500 mt-0.5">Kiểm soát thời lượng, tỷ lệ trả lời tối thiểu và tự động khóa đầu vào khi Học viên làm bài đầu tiên.</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setForm(PLACEMENT_DEFAULTS)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-zinc-300 text-xs font-bold text-zinc-700 hover:bg-zinc-50 cursor-pointer self-start"
        >
          <RotateCcw className="w-3.5 h-3.5" /> Mặc định
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
        <label className="flex items-center justify-between p-3.5 rounded-2xl bg-zinc-50 border border-zinc-200/80 cursor-pointer">
          <div>
            <span className="font-bold text-zinc-800 block">Bật Quick Placement Test (~12 phút)</span>
            <span className="text-[11px] text-zinc-500">Cho phép học viên làm bài chẩn đoán L+R nhanh ngay trên Learning Profile</span>
          </div>
          <input
            type="checkbox"
            checked={form.enabled}
            onChange={(e) => setForm((p) => ({ ...p, enabled: e.target.checked }))}
            className="w-4 h-4 accent-[#932120] cursor-pointer"
          />
        </label>

        <label className="flex items-center justify-between p-3.5 rounded-2xl bg-zinc-50 border border-zinc-200/80 cursor-pointer">
          <div>
            <span className="font-bold text-zinc-800 block">Tự động khóa Baseline ở bài đánh giá hợp lệ đầu tiên</span>
            <span className="text-[11px] text-zinc-500">Học viên chưa đo làm bài hợp lệ đầu tiên sẽ tự chốt auto_first_valid</span>
          </div>
          <input
            type="checkbox"
            checked={form.auto_lock_first_valid_attempt}
            onChange={(e) => setForm((p) => ({ ...p, auto_lock_first_valid_attempt: e.target.checked }))}
            className="w-4 h-4 accent-[#932120] cursor-pointer"
          />
        </label>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-3.5">
        {NUM_FIELDS.map((f) => (
          <label key={f.key} className="block p-3.5 rounded-2xl bg-zinc-50/80 border border-zinc-200/80 space-y-1.5">
            <span className="block text-xs font-bold text-zinc-800">{f.label}</span>
            <input
              type="number"
              min={f.min}
              max={f.max}
              step={f.step ?? 1}
              value={form[f.key]}
              onChange={(e) =>
                setForm((p) => ({
                  ...p,
                  [f.key]: Math.max(f.min, Math.min(f.max, Number(e.target.value) || f.min)),
                }))
              }
              className="w-full px-3 py-1.5 rounded-xl border border-zinc-300 bg-white text-sm font-black text-[#932120] focus:outline-none focus:ring-1 focus:ring-[#932120]"
            />
          </label>
        ))}
      </div>

      <div className="flex justify-end pt-2 border-t border-zinc-100">
        <button
          type="submit"
          disabled={savingKey === "placement_config"}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#932120] hover:bg-[#7a1a19] text-white text-xs sm:text-sm font-bold shadow-xs cursor-pointer disabled:opacity-60"
        >
          {savingKey === "placement_config" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
          <span>Lưu Cấu Hình Placement</span>
        </button>
      </div>
    </form>
  );
}
