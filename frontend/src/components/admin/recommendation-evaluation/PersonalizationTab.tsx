"use client";

import React from "react";
import { Compass, Layers, Sparkles, Target } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { KpiCard } from "@/components/admin/statistics/KpiCard";
import type { RecEvalPersonalizationData } from "@/types/admin-recommendation-evaluation";

const SKILLS = ["listening", "reading", "writing", "speaking"];

export function PersonalizationTab({ data }: { data: RecEvalPersonalizationData }) {
  const skillRows = SKILLS.map((sk) => ({
    skill: sk.toUpperCase(),
    next_step: data.priority_skill_by_engine.next_step[sk] || 0,
    roadmap: data.priority_skill_by_engine.roadmap[sk] || 0,
  }));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard index={0} tone="crimson" title="Độ đa dạng danh sách" value={String(data.diversity.unique_lists)} icon={<Layers className="w-5 h-5 text-[#932120]" />} subtext={`${data.diversity.lists_per_learner.toFixed(2)} danh sách / learner`} />
        <KpiCard index={1} tone="sky" title="Đề khác nhau được gợi ý" value={String(data.diversity.unique_tests_recommended)} icon={<Compass className="w-5 h-5 text-sky-600" />} subtext={`Trên ${data.diversity.unique_learners} học viên`} />
        <KpiCard index={2} tone="emerald" title="Lượt đổi mục tiêu" value={String(data.goal_history.changes_count)} icon={<Target className="w-5 h-5 text-emerald-600" />} subtext={`${data.goal_history.learners_changed_count} học viên đổi trong ${data.window_days} ngày`} />
        <KpiCard index={3} tone="amber" title="TB dự đoán đúng (A)" value={data.engine_a_avg_predicted_correct === null ? "—" : `${(data.engine_a_avg_predicted_correct * 100).toFixed(1)}%`} icon={<Sparkles className="w-5 h-5 text-amber-600" />} subtext="Trung bình p(correct) của Engine A" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs">
          <h3 className="text-base font-bold text-zinc-900 mb-4">Kỹ năng ưu tiên theo Engine</h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={skillRows}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e4e4e7" />
                <XAxis dataKey="skill" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis allowDecimals={false} fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip />
                <Legend />
                <Bar dataKey="next_step" name="Engine A (next_step)" fill="#0284c7" radius={[6, 6, 0, 0]} />
                <Bar dataKey="roadmap" name="Engine B (roadmap)" fill="#932120" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs">
          <h3 className="text-base font-bold text-zinc-900 mb-4">Phân bố band mục tiêu hiện tại</h3>
          {data.goal_history.current_target_distribution.length === 0 ? (
            <p className="text-sm text-zinc-500">Chưa có dữ liệu mục tiêu overall từ học viên.</p>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.goal_history.current_target_distribution}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e4e4e7" />
                  <XAxis dataKey="band" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis allowDecimals={false} fontSize={12} tickLine={false} axisLine={false} />
                  <Tooltip />
                  <Bar dataKey="count" name="Số học viên" fill="#059669" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="bg-white p-5 rounded-2xl border border-zinc-200 shadow-xs">
        <h3 className="text-base font-bold text-zinc-900 mb-3">Top 10 dạng câu / tiêu chí yếu được gợi ý</h3>
        {data.top_weak_spots.length === 0 ? (
          <p className="text-sm text-zinc-500">Chưa có dữ liệu `weak_spot` trong {data.window_days} ngày.</p>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
            {data.top_weak_spots.map((w, idx) => (
              <div key={w.label} className="p-3 rounded-xl bg-zinc-50 border border-zinc-200 flex items-center justify-between gap-2 text-xs">
                <span className="font-semibold text-zinc-800 truncate">{idx + 1}. {w.label}</span>
                <span className="font-bold text-[#932120] tabular-nums">{w.count}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
