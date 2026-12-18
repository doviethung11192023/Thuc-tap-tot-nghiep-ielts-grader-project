"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Loader2, RotateCcw } from "lucide-react";
import {
  getRecEvalExperiments,
  getRecEvalFunnel,
  getRecEvalOverview,
  getRecEvalPersonalization,
} from "@/services/admin-recommendation-evaluation";
import { OverviewTab } from "@/components/admin/recommendation-evaluation/OverviewTab";
import { FunnelTab } from "@/components/admin/recommendation-evaluation/FunnelTab";
import { ExperimentsTab } from "@/components/admin/recommendation-evaluation/ExperimentsTab";
import { PersonalizationTab } from "@/components/admin/recommendation-evaluation/PersonalizationTab";
import type { FunnelEngineFilter, WindowDays } from "@/types/admin-recommendation-evaluation";

type TabId = "overview" | "funnel" | "experiments" | "personalization";

const TABS: Array<{ id: TabId; label: string }> = [
  { id: "overview", label: "Tổng quan 4 tầng" },
  { id: "funnel", label: "Hành vi (Tầng 3)" },
  { id: "experiments", label: "Thực nghiệm (Tầng 4)" },
  { id: "personalization", label: "Cá nhân hoá & mục tiêu" },
];

export default function AdminRecommendationEvaluationPage() {
  const [days, setDays] = useState<WindowDays>(30);
  const [tab, setTab] = useState<TabId>("overview");
  const [engineFilter, setEngineFilter] = useState<FunnelEngineFilter>("all");
  const queryClient = useQueryClient();

  const overviewQ = useQuery({ queryKey: ["admin-rec-eval-overview", days], queryFn: () => getRecEvalOverview(days), enabled: tab === "overview" });
  const funnelQ = useQuery({ queryKey: ["admin-rec-eval-funnel", days, engineFilter], queryFn: () => getRecEvalFunnel(days, engineFilter), enabled: tab === "funnel" });
  const expQ = useQuery({ queryKey: ["admin-rec-eval-exp", days], queryFn: () => getRecEvalExperiments(days), enabled: tab === "experiments" });
  const persQ = useQuery({ queryKey: ["admin-rec-eval-pers", days], queryFn: () => getRecEvalPersonalization(days), enabled: tab === "personalization" });

  const activeQ = tab === "overview" ? overviewQ : tab === "funnel" ? funnelQ : tab === "experiments" ? expQ : persQ;
  const activeNote = activeQ.data?.data_note;
  const isTruncated = activeQ.data?.truncated;

  function invalidateAll() {
    void queryClient.invalidateQueries({ queryKey: ["admin-rec-eval-overview"] });
    void queryClient.invalidateQueries({ queryKey: ["admin-rec-eval-funnel"] });
    void queryClient.invalidateQueries({ queryKey: ["admin-rec-eval-exp"] });
    void queryClient.invalidateQueries({ queryKey: ["admin-rec-eval-pers"] });
  }

  return (
    <div className="space-y-6 w-full">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-zinc-900 tracking-tight">Đánh giá gợi ý & cá nhân hoá</h1>
          <p className="text-sm text-zinc-500 mt-1">Theo dõi khung đánh giá 4 tầng, hành vi sử dụng, thực nghiệm A/A–MRT–RCT và độ đa dạng gợi ý</p>
        </div>
        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-xl border border-zinc-200 bg-white p-1 gap-1">
            {([7, 30, 90] as WindowDays[]).map((d) => (
              <button
                key={d}
                type="button"
                onClick={() => setDays(d)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${days === d ? "bg-[#932120] text-white" : "text-zinc-600 hover:bg-zinc-100"}`}
              >
                {d} ngày
              </button>
            ))}
          </div>
          <button type="button" onClick={invalidateAll} className="min-h-[40px] bg-white border border-zinc-200 rounded-xl px-3.5 py-2 text-xs font-semibold text-zinc-700 hover:bg-zinc-50 inline-flex items-center gap-1.5">
            <RotateCcw className="w-4 h-4" /> Làm mới
          </button>
        </div>
      </div>

      {activeNote && (
        <div className="flex items-start gap-2.5 p-3.5 rounded-2xl border border-amber-300 bg-amber-50 text-amber-900 text-xs sm:text-sm font-medium">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-700" />
          <span>{activeNote}{isTruncated ? " (Lưu ý: số dòng đạt giới hạn 20.000 — hãy thu hẹp cửa sổ ngày.)" : ""}</span>
        </div>
      )}

      <div className="flex flex-wrap gap-2 border-b border-zinc-200 pb-2">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition-colors ${
              tab === t.id ? "bg-[#932120] text-white shadow-xs" : "bg-white text-zinc-600 border border-zinc-200 hover:bg-zinc-50"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeQ.isLoading && (
        <div className="flex items-center justify-center min-h-[40vh]">
          <Loader2 className="w-7 h-7 animate-spin text-[#932120]" />
        </div>
      )}

      {activeQ.isError && !activeQ.isLoading && (
        <div className="p-6 rounded-2xl border border-red-200 bg-red-50 text-sm text-red-700">
          Không tải được dữ liệu đánh giá gợi ý. Kiểm tra quyền Admin hoặc kết nối Core API.
        </div>
      )}

      {!activeQ.isLoading && !activeQ.isError && (
        <>
          {tab === "overview" && overviewQ.data && <OverviewTab overview={overviewQ.data} />}
          {tab === "funnel" && funnelQ.data && <FunnelTab data={funnelQ.data} engineFilter={engineFilter} onEngineChange={setEngineFilter} />}
          {tab === "experiments" && expQ.data && <ExperimentsTab data={expQ.data} onConfigUpdated={invalidateAll} />}
          {tab === "personalization" && persQ.data && <PersonalizationTab data={persQ.data} />}
        </>
      )}
    </div>
  );
}
