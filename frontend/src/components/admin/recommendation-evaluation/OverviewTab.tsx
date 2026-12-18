"use client";

import React from "react";
import { Award, CheckCircle2, Layers, ShieldAlert, TrendingUp } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { KpiCard } from "@/components/admin/statistics/KpiCard";
import type { RecEvalOverviewData } from "@/types/admin-recommendation-evaluation";

const TIER_ROWS = [
  { tier: "Tầng 1", q: "Dự đoán câu kế tiếp?", method: "Offline Elo vs 7 baseline + mô phỏng", status: "Đã chạy – minh hoạ quy trình + kiểm chứng mô phỏng" },
  { tier: "Tầng 2", q: "Gợi ý có hợp lý?", method: "Chấm mù 20 hồ sơ giả định (IELTS 8.0)", status: "Đã chạy – vòng 1 + chấm lại 5 hồ sơ" },
  { tier: "Tầng 3", q: "Người học có dùng?", method: "Log hiển thị → bấm → làm → xong", status: "Chờ dữ liệu thật sau khi bật ghi log" },
  { tier: "Tầng 4", q: "Có tiến bộ hơn?", method: "Micro-randomized & RCT pilot", status: "Đã code chia nhóm + pipeline kiểm chứng mô phỏng" },
];

const CRITERIA_LABELS: Record<string, string> = {
  relevance: "Đúng điểm yếu",
  personalization: "Cá nhân hoá",
  progression: "Trình tự hợp lý",
  completeness: "Độ đầy đủ",
  feasibility: "Khả thi",
  goal_alignment: "Khớp mục tiêu",
};

const PIPELINE_LABELS: Record<string, string> = {
  mrt_type1_error: "Sai số loại I MRT (OR=1)",
  mrt_ci_coverage_and_bias: "Độ phủ CI & bias MRT (OR=1,5)",
  rct_power: "Power RCT (d=0,5)",
  rct_type1_error: "Sai số loại I RCT (d=0)",
  srm_check: "Phát hiện lệch SRM (60/40 vs 50/50)",
  funnel_recovery: "Khôi phục tỷ lệ Funnel (95% CI)",
};

export function OverviewTab({ overview }: { overview: RecEvalOverviewData }) {
  const snap = overview.snapshot;
  const activeExp = overview.flags.experiment_config.effective_active;
  const logOn = overview.flags.recommendation_tracking.logging_enabled;

  const compositeChart = snap
    ? [
        { name: "Engine A (Bước tiếp)", score: Number(snap.tier2.composite.engine_a.mean.toFixed(2)), fill: "#0284c7" },
        { name: "Engine B (Lộ trình)", score: Number(snap.tier2.composite.engine_b.mean.toFixed(2)), fill: "#932120" },
        { name: "B1 (Giáo trình chung)", score: Number(snap.tier2.composite.b1.mean.toFixed(2)), fill: "#71717a" },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard index={0} tone="crimson" title="Ghi log Tầng 3" value={logOn ? "Đang bật" : "Đang tắt"} icon={<TrendingUp className="w-5 h-5 text-[#932120]" />} subtext={`${overview.counts.impressions} impressions / ${overview.window_days} ngày`} />
        <KpiCard index={1} tone="sky" title="Thực nghiệm Tầng 4" value={activeExp === "none" ? "Đang tắt" : activeExp.toUpperCase()} icon={<Layers className="w-5 h-5 text-sky-600" />} subtext={`${overview.counts.learners} learners (đã loại ${overview.excluded_count} nội bộ)`} />
        {snap && (
          <>
            <KpiCard index={2} tone="emerald" title="Tầng 1 — AUC Elo" value={snap.tier1.simulated.models["M4 Elo (production)"].auc.toFixed(3)} icon={<Award className="w-5 h-5 text-emerald-600" />} subtext={`Mô phỏng (Oracle ${snap.tier1.simulated.models["ORACLE (true theta, b)"].auc.toFixed(3)}); thật split 0,7 = ${snap.tier1.real_split.models["M4 Elo (production)"].auc.toFixed(3)}`} />
            <KpiCard index={3} tone="amber" title="Tầng 2 — ICC lặp lại" value={snap.tier2.stability.composite_icc.icc.toFixed(3)} icon={<CheckCircle2 className="w-5 h-5 text-amber-600" />} subtext={`${snap.tier2.stability_label} (item ICC ${snap.tier2.stability.item_icc.icc.toFixed(3)})`} />
          </>
        )}
      </div>

      <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs overflow-x-auto">
        <h3 className="text-base font-bold text-zinc-900 mb-3">Khung đánh giá 4 tầng và trạng thái hiện tại</h3>
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-zinc-500 border-b border-zinc-200">
            <tr><th className="py-2 pr-3">Tầng</th><th className="py-2 pr-3">Câu hỏi chính</th><th className="py-2 pr-3">Phương pháp</th><th className="py-2">Trạng thái</th></tr>
          </thead>
          <tbody className="divide-y divide-zinc-100">
            {TIER_ROWS.map((r) => (
              <tr key={r.tier}>
                <td className="py-2.5 pr-3 font-bold text-[#932120] whitespace-nowrap">{r.tier}</td>
                <td className="py-2.5 pr-3 text-zinc-800 font-medium">{r.q}</td>
                <td className="py-2.5 pr-3 text-zinc-600">{r.method}</td>
                <td className="py-2.5 text-zinc-700">{r.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {!snap ? (
        <div className="p-6 bg-zinc-50 border border-dashed border-zinc-300 rounded-2xl text-sm text-zinc-600">
          Chưa tìm thấy snapshot kết quả Tầng 1–2 (`evaluation_results_snapshot.json`). Chạy exporter trong `evaluation/` để nạp số liệu tĩnh.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs space-y-4">
              <div>
                <h3 className="text-base font-bold text-zinc-900">Tầng 2 — Điểm tổng hợp 3 phương pháp (thang 1–5)</h3>
                <p className="text-xs text-zinc-500 mt-0.5">{snap.tier2.limitation} · Friedman χ² = {snap.tier2.friedman.chi2.toFixed(1)}, p = {snap.tier2.friedman.p.toExponential(2)}, W = {snap.tier2.friedman.kendall_w.toFixed(2)}</p>
              </div>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={compositeChart}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e4e4e7" />
                    <XAxis dataKey="name" fontSize={12} tickLine={false} axisLine={false} />
                    <YAxis domain={[0, 5]} fontSize={12} tickLine={false} axisLine={false} />
                    <Tooltip />
                    <Bar dataKey="score" name="Điểm TB" radius={[8, 8, 0, 0]}>
                      {compositeChart.map((entry) => <Cell key={entry.name} fill={entry.fill} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="grid grid-cols-3 gap-2 text-xs">
                <div className="p-2.5 bg-zinc-50 rounded-xl"><div className="font-semibold text-zinc-600">Engine B</div><div className="text-base font-bold text-[#932120]">{snap.tier2.composite.engine_b.mean.toFixed(2)} ± {snap.tier2.composite.engine_b.sd.toFixed(2)}</div><div>Best-choice: {snap.tier2.best_choice.engine_b.count}/20</div></div>
                <div className="p-2.5 bg-zinc-50 rounded-xl"><div className="font-semibold text-zinc-600">Engine A</div><div className="text-base font-bold text-sky-700">{snap.tier2.composite.engine_a.mean.toFixed(2)} ± {snap.tier2.composite.engine_a.sd.toFixed(2)}</div><div>Best-choice: {snap.tier2.best_choice.engine_a.count}/20</div></div>
                <div className="p-2.5 bg-zinc-50 rounded-xl"><div className="font-semibold text-zinc-600">B1 chung</div><div className="text-base font-bold text-zinc-700">{snap.tier2.composite.b1.mean.toFixed(2)} ± {snap.tier2.composite.b1.sd.toFixed(2)}</div><div>Best-choice: {snap.tier2.best_choice.b1.count}/20</div></div>
              </div>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs space-y-3">
              <h3 className="text-base font-bold text-zinc-900">Tầng 2 — 6 tiêu chí chi tiết & cặp so sánh (Holm)</h3>
              <table className="w-full text-xs text-left">
                <thead className="text-zinc-500 border-b border-zinc-200">
                  <tr><th className="py-1.5">Tiêu chí</th><th className="py-1.5 text-right">Engine A</th><th className="py-1.5 text-right">Engine B</th><th className="py-1.5 text-right">B1</th></tr>
                </thead>
                <tbody className="divide-y divide-zinc-100">
                  {Object.entries(snap.tier2.criteria).map(([k, v]) => (
                    <tr key={k}><td className="py-1.5 font-medium text-zinc-800">{CRITERIA_LABELS[k] || k}</td><td className="py-1.5 text-right tabular-nums">{v.engine_a.toFixed(2)}</td><td className="py-1.5 text-right font-semibold text-[#932120] tabular-nums">{v.engine_b.toFixed(2)}</td><td className="py-1.5 text-right tabular-nums text-zinc-500">{v.b1.toFixed(2)}</td></tr>
                  ))}
                </tbody>
              </table>
              <div className="pt-2 border-t border-zinc-100 space-y-1 text-xs text-zinc-600">
                {snap.tier2.pairwise.map((pw) => (
                  <div key={pw.label} className="flex justify-between"><span>{pw.label}</span><span className="font-mono">Δ={pw.mean_diff >= 0 ? "+" : ""}{pw.mean_diff.toFixed(2)} [{pw.ci_low.toFixed(2)}; {pw.ci_high.toFixed(2)}], p_holm={pw.p_holm.toFixed(4)}, r={pw.r.toFixed(2)}</span></div>
                ))}
                <p className="text-[11px] text-amber-700 pt-1">{snap.tier1.label} ({snap.tier1.real_split.test_learners} learners / {snap.tier1.real_split.n_test} câu test).</p>
              </div>
            </div>
          </div>

          <div className="bg-amber-50/70 border border-amber-200 p-5 rounded-2xl space-y-3">
            <div className="flex items-center gap-2 text-amber-900 font-bold text-sm">
              <ShieldAlert className="w-4 h-4 shrink-0" /> Kiểm chứng pipeline Tầng 3–4 — {snap.tier34_pipeline_check.label}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 text-xs">
              {Object.entries(snap.tier34_pipeline_check.checks).map(([k, c]) => (
                <div key={k} className="bg-white/90 border border-amber-200 rounded-xl p-3 flex items-center justify-between gap-2">
                  <span className="font-medium text-zinc-800">{PIPELINE_LABELS[k] || k}</span>
                  <span className={`px-2 py-0.5 rounded-full font-bold ${c.pass ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-700"}`}>{c.pass ? "Đạt" : "Lỗi"}</span>
                </div>
              ))}
            </div>
            <p className="text-[11px] text-zinc-500">Nguồn snapshot: commit `{snap.source_commit}` · tạo lúc `{snap.generated_at}`</p>
          </div>
        </>
      )}
    </div>
  );
}
