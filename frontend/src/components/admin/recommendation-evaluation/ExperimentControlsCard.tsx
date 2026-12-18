"use client";

import React, { useState } from "react";
import { AlertTriangle, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { updateRecEvalSetting } from "@/services/admin-recommendation-evaluation";
import type { ExperimentMode, TrackingFlags } from "@/types/admin-recommendation-evaluation";

interface ExperimentControlsCardProps {
  flags: TrackingFlags;
  onSaved: () => void;
}

const CONFIRM_PHRASE = "BẬT THỰC NGHIỆM";

function toLocalInput(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function toUtcIso(localVal: string): string | null {
  if (!localVal.trim()) return null;
  const d = new Date(localVal);
  return Number.isNaN(d.getTime()) ? null : d.toISOString();
}

export function ExperimentControlsCard({ flags, onSaved }: ExperimentControlsCardProps) {
  const cfg = flags.experiment_config;
  const [loggingOn, setLoggingOn] = useState(flags.recommendation_tracking.logging_enabled);
  const [active, setActive] = useState<ExperimentMode>(cfg.active);
  const [startsAt, setStartsAt] = useState(() => toLocalInput(cfg.starts_at));
  const [endsAt, setEndsAt] = useState(() => toLocalInput(cfg.ends_at));
  const [pendingAction, setPendingAction] = useState<"logging" | "experiment" | null>(null);
  const [phrase, setPhrase] = useState("");
  const [saving, setSaving] = useState(false);

  const needsPhrase = pendingAction === "experiment" && (active === "mrt" || active === "rct");

  async function confirmSave() {
    if (needsPhrase && phrase.trim() !== CONFIRM_PHRASE) {
      toast.error(`Hãy nhập đúng cụm "${CONFIRM_PHRASE}" để xác nhận`);
      return;
    }
    setSaving(true);
    try {
      if (pendingAction === "logging") {
        await updateRecEvalSetting("recommendation_tracking", { logging_enabled: loggingOn });
        toast.success(`Đã ${loggingOn ? "bật" : "tắt"} ghi log gợi ý`);
      } else if (pendingAction === "experiment") {
        await updateRecEvalSetting("experiment_config", {
          active,
          aa_key: cfg.aa_key,
          mrt_key: cfg.mrt_key,
          rct_key: cfg.rct_key,
          p_treatment: cfg.p_treatment,
          consent_version: cfg.consent_version,
          starts_at: toUtcIso(startsAt),
          ends_at: toUtcIso(endsAt),
        });
        toast.success(`Đã lưu cấu hình thực nghiệm (${active})`);
      }
      setPendingAction(null);
      setPhrase("");
      onSaved();
    } catch {
      toast.error("Không lưu được cấu hình (kiểm tra lại khung giờ hoặc quyền Admin)");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-bold text-zinc-900">Điều khiển cờ ghi log & thực nghiệm (có ghi Audit Log)</h3>
        <span className="text-xs font-medium text-amber-800 bg-amber-50 border border-amber-200 px-3 py-1 rounded-full">
          Chỉ bật thực nghiệm khi có người học thật đã đồng ý
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="p-4 rounded-xl border border-zinc-200 bg-zinc-50/70 space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm font-bold text-zinc-900">Ghi log gợi ý (`logging_enabled`)</div>
              <div className="text-xs text-zinc-500">Bật để ghi nhận impressions và gắn nguồn lượt bấm gợi ý.</div>
            </div>
            <label className="inline-flex items-center gap-2 text-xs font-semibold cursor-pointer">
              <input type="checkbox" checked={loggingOn} onChange={(e) => setLoggingOn(e.target.checked)} className="h-4 w-4 accent-[#932120]" />
              {loggingOn ? "Bật" : "Tắt"}
            </label>
          </div>
          <button
            type="button"
            disabled={loggingOn === flags.recommendation_tracking.logging_enabled}
            onClick={() => setPendingAction("logging")}
            className="px-4 py-2 rounded-xl bg-[#932120] text-white text-xs font-bold disabled:opacity-40 hover:bg-[#7a1a19]"
          >
            Lưu trạng thái ghi log
          </button>
        </div>

        <div className="p-4 rounded-xl border border-zinc-200 bg-zinc-50/70 space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
            <label className="space-y-1">
              <span className="font-semibold text-zinc-700">Chế độ thực nghiệm</span>
              <select value={active} onChange={(e) => setActive(e.target.value as ExperimentMode)} className="w-full rounded-lg border border-zinc-300 bg-white px-2.5 py-2">
                <option value="none">none (Đang tắt)</option>
                <option value="aa">aa (Kiểm thử A/A)</option>
                <option value="mrt">mrt (Micro-randomized)</option>
                <option value="rct">rct (Pilot RCT)</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-zinc-700">Bắt đầu (tuỳ chọn)</span>
              <input type="datetime-local" value={startsAt} onChange={(e) => setStartsAt(e.target.value)} className="w-full rounded-lg border border-zinc-300 bg-white px-2 py-2" />
            </label>
            <label className="space-y-1">
              <span className="font-semibold text-zinc-700">Kết thúc (tuỳ chọn)</span>
              <input type="datetime-local" value={endsAt} onChange={(e) => setEndsAt(e.target.value)} className="w-full rounded-lg border border-zinc-300 bg-white px-2 py-2" />
            </label>
          </div>
          <button
            type="button"
            onClick={() => { setPhrase(""); setPendingAction("experiment"); }}
            className="px-4 py-2 rounded-xl bg-zinc-900 text-white text-xs font-bold hover:bg-zinc-800"
          >
            Áp dụng cấu hình thực nghiệm
          </button>
        </div>
      </div>

      {pendingAction && (
        <div className="p-4 rounded-xl border border-amber-300 bg-amber-50 space-y-3 text-xs">
          <div className="flex items-start gap-2 text-amber-950 font-semibold">
            {needsPhrase ? <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" /> : <ShieldCheck className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />}
            <div>
              {pendingAction === "logging"
                ? `Xác nhận ${loggingOn ? "BẬT" : "TẮT"} ghi log gợi ý. Thao tác có hiệu lực tối đa sau 120s TTL ở các worker.`
                : `Xác nhận đổi experiment_config sang '${active}'. Khi bật mrt/rct, người học đã đồng ý sẽ được chia nhánh ngẫu nhiên (treatment / control B1).`}
            </div>
          </div>
          {needsPhrase && (
            <input
              type="text"
              value={phrase}
              onChange={(e) => setPhrase(e.target.value)}
              placeholder={`Gõ chính xác "${CONFIRM_PHRASE}" để xác nhận`}
              className="w-full max-w-sm rounded-lg border border-red-300 bg-white px-3 py-2 text-xs"
            />
          )}
          <div className="flex gap-2">
            <button type="button" disabled={saving} onClick={() => void confirmSave()} className="px-4 py-1.5 rounded-lg bg-[#932120] text-white font-bold">
              {saving ? "Đang lưu..." : "Xác nhận lưu"}
            </button>
            <button type="button" disabled={saving} onClick={() => setPendingAction(null)} className="px-4 py-1.5 rounded-lg border border-zinc-300 bg-white text-zinc-700 font-semibold">
              Huỷ
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
