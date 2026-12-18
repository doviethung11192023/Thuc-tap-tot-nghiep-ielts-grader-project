"use client";

import React from "react";
import { AlertTriangle, FlaskConical, UserCheck, UserMinus } from "lucide-react";
import { KpiCard } from "@/components/admin/statistics/KpiCard";
import { ExperimentControlsCard } from "./ExperimentControlsCard";
import type { RecEvalExperimentsData } from "@/types/admin-recommendation-evaluation";

interface ExperimentsTabProps {
  data: RecEvalExperimentsData;
  onConfigUpdated: () => void;
}

export function ExperimentsTab({ data, onConfigUpdated }: ExperimentsTabProps) {
  const cfg = data.flags.experiment_config;
  const logOn = data.flags.recommendation_tracking.logging_enabled;
  const activeMode = cfg.effective_active;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className={`px-3 py-1 rounded-full text-xs font-bold ${logOn ? "bg-emerald-100 text-emerald-800" : "bg-zinc-200 text-zinc-700"}`}>
          Ghi log: {logOn ? "Đang bật" : "Đang tắt"}
        </span>
        <span className={`px-3 py-1 rounded-full text-xs font-bold ${activeMode === "none" ? "bg-zinc-200 text-zinc-700" : "bg-amber-100 text-amber-900"}`}>
          {activeMode === "none" ? "Thực nghiệm: Đang tắt" : `Đang chạy: ${activeMode.toUpperCase()} (${cfg.experiment_key || ""})`}
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <KpiCard index={0} tone="emerald" title="Đồng thuận hiệu lực" value={String(data.consents.active)} icon={<UserCheck className="w-5 h-5 text-emerald-600" />} subtext={`Tổng bản ghi: ${data.consents.total}`} />
        <KpiCard index={1} tone="amber" title="Đã rút đồng thuận" value={String(data.consents.withdrawn)} icon={<UserMinus className="w-5 h-5 text-amber-600" />} subtext="Ngừng chia nhánh ngay khi rút" />
        <KpiCard index={2} tone="crimson" title="Tỷ lệ chia treatment" value={`${Math.round(cfg.p_treatment * 100)}%`} icon={<FlaskConical className="w-5 h-5 text-[#932120]" />} subtext={`Phiên bản đồng thuận: ${cfg.consent_version}`} />
      </div>

      <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs overflow-x-auto">
        <h3 className="text-base font-bold text-zinc-900 mb-3">Impressions theo nhánh & kiểm tra lệch SRM</h3>
        {data.impressions_by_experiment.length === 0 ? (
          <p className="text-sm text-zinc-500">Chưa có impression nào gắn nhánh thực nghiệm trong {data.window_days} ngày.</p>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-zinc-500 border-b border-zinc-200">
              <tr><th className="py-2 pr-3">Khoá thực nghiệm</th><th className="py-2 pr-3 text-right">Treatment</th><th className="py-2 pr-3 text-right">Control</th><th className="py-2 pr-3 text-right">Tổng</th><th className="py-2">SRM (p)</th></tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {data.impressions_by_experiment.map((row) => (
                <tr key={row.experiment_key}>
                  <td className="py-2.5 pr-3 font-mono text-xs font-semibold text-zinc-800">{row.experiment_key}</td>
                  <td className="py-2.5 pr-3 text-right tabular-nums">{row.treatment}</td>
                  <td className="py-2.5 pr-3 text-right tabular-nums">{row.control}</td>
                  <td className="py-2.5 pr-3 text-right font-semibold tabular-nums">{row.total}</td>
                  <td className="py-2.5">
                    {row.srm.alert ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-red-100 text-red-700 text-xs font-bold">
                        <AlertTriangle className="w-3.5 h-3.5" /> Lệch p={row.srm.p.toExponential(2)}
                      </span>
                    ) : (
                      <span className="text-xs text-emerald-700 font-semibold">Bình thường (p={row.srm.p.toFixed(3)})</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {data.assignments_by_experiment.length > 0 && (
        <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs overflow-x-auto">
          <h3 className="text-base font-bold text-zinc-900 mb-3">Danh sách gán nhánh (`experiment_assignments`)</h3>
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-zinc-500 border-b border-zinc-200">
              <tr><th className="py-2 pr-3">Khoá</th><th className="py-2 pr-3 text-right">Treatment</th><th className="py-2 pr-3 text-right">Control</th><th className="py-2 pr-3 text-right">Đã rút</th><th className="py-2 text-right">Tổng</th></tr>
            </thead>
            <tbody className="divide-y divide-zinc-100">
              {data.assignments_by_experiment.map((row) => (
                <tr key={row.experiment_key}>
                  <td className="py-2 pr-3 font-mono text-xs">{row.experiment_key}</td>
                  <td className="py-2 pr-3 text-right tabular-nums">{row.treatment}</td>
                  <td className="py-2 pr-3 text-right tabular-nums">{row.control}</td>
                  <td className="py-2 pr-3 text-right tabular-nums text-zinc-500">{row.withdrawn}</td>
                  <td className="py-2 text-right font-semibold tabular-nums">{row.total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <ExperimentControlsCard flags={data.flags} onSaved={onConfigUpdated} />
    </div>
  );
}
