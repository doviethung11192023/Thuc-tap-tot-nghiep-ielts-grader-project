"use client";

import React from "react";
import { Activity, CheckSquare, Eye, Repeat, TrendingUp, Users } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { KpiCard } from "@/components/admin/statistics/KpiCard";
import type { FunnelEngineFilter, RecEvalFunnelData } from "@/types/admin-recommendation-evaluation";

interface FunnelTabProps {
  data: RecEvalFunnelData;
  engineFilter: FunnelEngineFilter;
  onEngineChange: (eng: FunnelEngineFilter) => void;
}

const ENGINE_OPTIONS: Array<{ value: FunnelEngineFilter; label: string }> = [
  { value: "all", label: "Tất cả engine" },
  { value: "next_step", label: "Engine A (Bước tiếp theo)" },
  { value: "roadmap", label: "Engine B (Lộ trình)" },
];

export function FunnelTab({ data, engineFilter, onEngineChange }: FunnelTabProps) {
  const ov = data.overall;
  const pct = (rate: number) => `${(rate * 100).toFixed(1)}%`;

  const funnelStages = [
    { stage: "Hiển thị (100%)", count: ov.impressions },
    { stage: "Bắt đầu & giữ 24h", count: ov.start_and_keep_24h.count },
    { stage: "Chấm điểm hợp lệ", count: ov.valid_completion.count },
    { stage: "Làm theo trong 7 ngày", count: ov.follow_7d.count },
  ];

  const rankRows = [
    { rank: "Hạng 1", count: ov.rank_distribution["1"] },
    { rank: "Hạng 2", count: ov.rank_distribution["2"] },
    { rank: "Hạng 3", count: ov.rank_distribution["3"] },
    { rank: "Khác", count: ov.rank_distribution.other },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="text-sm text-zinc-600">Lọc theo engine gợi ý (dữ liệu đã loại {data.excluded_count} tài khoản nội bộ)</div>
        <div className="inline-flex rounded-xl border border-zinc-200 bg-white p-1 gap-1">
          {ENGINE_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => onEngineChange(opt.value)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                engineFilter === opt.value ? "bg-[#932120] text-white" : "text-zinc-600 hover:bg-zinc-100"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {ov.impressions === 0 ? (
        <div className="bg-white border border-dashed border-zinc-300 rounded-2xl p-8 text-center text-sm text-zinc-600">
          Chưa có lượt hiển thị nào trong {data.window_days} ngày — {data.logging_enabled ? "chưa có học viên mở bảng gợi ý" : "ghi log đang tắt"}.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
            <KpiCard index={0} tone="crimson" title="Impressions" value={String(ov.impressions)} icon={<Eye className="w-5 h-5 text-[#932120]" />} subtext="Lượt hiển thị duy nhất/ngày" />
            <KpiCard index={1} tone="sky" title="Learners" value={String(ov.learners)} icon={<Users className="w-5 h-5 text-sky-600" />} subtext="Học viên có lượt hiển thị" />
            <KpiCard index={2} tone="emerald" title="Start & Keep 24h" value={pct(ov.start_and_keep_24h.rate)} icon={<Activity className="w-5 h-5 text-emerald-600" />} subtext={`${ov.start_and_keep_24h.count}/${ov.start_and_keep_24h.total} gợi ý`} />
            <KpiCard index={3} tone="emerald" title="Hoàn thành chấm" value={pct(ov.valid_completion.rate)} icon={<CheckSquare className="w-5 h-5 text-emerald-600" />} subtext={`${ov.valid_completion.count}/${ov.valid_completion.total} bài có nguồn`} />
            <KpiCard index={4} tone="amber" title="Follow 7 ngày" value={pct(ov.follow_7d.rate)} icon={<TrendingUp className="w-5 h-5 text-amber-600" />} subtext={`${ov.follow_7d.count}/${ov.follow_7d.total} đúng đề`} />
            <KpiCard index={5} tone="sky" title="Retention 7 ngày" value={pct(ov.retention_7d.rate)} icon={<Repeat className="w-5 h-5 text-sky-600" />} subtext={`${ov.retention_7d.count}/${ov.retention_7d.total} quay lại`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs">
              <h3 className="text-base font-bold text-zinc-900 mb-4">Phễu chuyển đổi hành vi (Tầng 3)</h3>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={funnelStages} layout="vertical" margin={{ left: 24 }}>
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e4e4e7" />
                    <XAxis type="number" fontSize={12} tickLine={false} axisLine={false} />
                    <YAxis type="category" dataKey="stage" width={145} fontSize={12} tickLine={false} axisLine={false} />
                    <Tooltip />
                    <Bar dataKey="count" name="Số lượng" fill="#932120" radius={[0, 8, 8, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs">
              <h3 className="text-base font-bold text-zinc-900 mb-4">Phân bố vị trí bấm (Rank 1–3)</h3>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rankRows}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e4e4e7" />
                    <XAxis dataKey="rank" fontSize={12} tickLine={false} axisLine={false} />
                    <YAxis allowDecimals={false} fontSize={12} tickLine={false} axisLine={false} />
                    <Tooltip />
                    <Bar dataKey="count" name="Số lượt bắt đầu" fill="#0284c7" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs">
            <h3 className="text-base font-bold text-zinc-900 mb-4">Diễn biến theo ngày (giờ VN)</h3>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={ov.daily_series}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e4e4e7" />
                  <XAxis dataKey="date" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis allowDecimals={false} fontSize={12} tickLine={false} axisLine={false} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="impressions" name="Impressions" stroke="#932120" strokeWidth={2.5} />
                  <Line type="monotone" dataKey="started_24h" name="Bắt đầu trong 24h" stroke="#059669" strokeWidth={2.5} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
