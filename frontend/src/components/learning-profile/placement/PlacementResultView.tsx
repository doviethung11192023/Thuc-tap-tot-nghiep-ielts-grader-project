"use client";

import React from "react";
import Link from "next/link";
import { Award, CheckCircle2, Compass, PenTool, Mic, ArrowRight, Sparkles } from "lucide-react";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import type { PlacementSubmitResult } from "@/types/learning-profile";

interface PlacementResultViewProps {
  result: PlacementSubmitResult;
}

const PROFILE_TOUR_ID = "tour-learning-profile";

export function PlacementResultView({ result }: PlacementResultViewProps) {
  const profileTourDone = useSiteGuideStore((s) => s.completedTours.includes(PROFILE_TOUR_ID));
  const startTour = useSiteGuideStore((s) => s.startTour);
  const weakList = result.breakdown?.question_type_breakdown || [];
  const lDetail = result.breakdown?.listening;
  const rDetail = result.breakdown?.reading;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-3xl border border-emerald-200 p-6 sm:p-8 shadow-xs space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-zinc-100 pb-5">
          <div className="space-y-1.5">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>Đã chốt Verified Baseline (Placement Test)</span>
            </span>
            <h1 className="text-2xl sm:text-3xl font-black text-zinc-900 tracking-tight">
              Kết Quả Chẩn Đoán Đầu Vào
            </h1>
            <p className="text-xs sm:text-sm text-zinc-600">
              Hệ thống đã cập nhật điểm nền và mở khóa lộ trình thích ứng cùng Huy hiệu Bứt phá theo dữ liệu thật.
            </p>
          </div>
          <div className="bg-gradient-to-br from-[#932120] to-[#741817] text-white rounded-2xl px-6 py-4 text-center shadow-sm shrink-0">
            <div className="text-[11px] font-bold uppercase tracking-wider opacity-85">Baseline Overall</div>
            <div className="text-4xl font-black tabular-nums mt-0.5">{Number(result.overall_band).toFixed(1)}</div>
            {result.irt_theta !== null && result.irt_theta !== undefined && (
              <div className="text-[10px] opacity-85 mt-0.5 tabular-nums">θ IRT: {Number(result.irt_theta).toFixed(2)}</div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 rounded-2xl bg-amber-50/60 border border-amber-200/80 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-amber-900 uppercase">Listening Placement</span>
              <span className="text-2xl font-black text-amber-800 tabular-nums">{Number(result.listening_band).toFixed(1)}</span>
            </div>
            <p className="text-xs text-zinc-700 tabular-nums">
              Đúng <strong>{result.listening_raw}/{result.listening_total}</strong> câu
              {lDetail ? ` • Quy đổi 40 câu: ${lDetail.scaled_40}/40 • Δ IRT: ${lDetail.irt_delta >= 0 ? "+" : ""}${lDetail.irt_delta}` : ""}
            </p>
          </div>

          <div className="p-4 rounded-2xl bg-emerald-50/60 border border-emerald-200/80 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-emerald-900 uppercase">Reading Placement</span>
              <span className="text-2xl font-black text-emerald-800 tabular-nums">{Number(result.reading_band).toFixed(1)}</span>
            </div>
            <p className="text-xs text-zinc-700 tabular-nums">
              Đúng <strong>{result.reading_raw}/{result.reading_total}</strong> câu
              {rDetail ? ` • Quy đổi 40 câu: ${rDetail.scaled_40}/40 • Δ IRT: ${rDetail.irt_delta >= 0 ? "+" : ""}${rDetail.irt_delta}` : ""}
            </p>
          </div>
        </div>

        {weakList.length > 0 && (
          <div className="space-y-2.5">
            <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-600 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-[#932120]" />
              <span>Phân tích độ chính xác theo dạng câu hỏi</span>
            </h3>
            <div className="flex flex-wrap gap-2">
              {weakList.map((w) => (
                <div
                  key={w.question_type}
                  className={`px-3 py-1.5 rounded-xl border text-xs font-semibold tabular-nums ${
                    w.accuracy < 60
                      ? "bg-rose-50 border-rose-200 text-rose-800"
                      : "bg-zinc-50 border-zinc-200 text-zinc-800"
                  }`}
                >
                  {w.question_type.replace(/_/g, " ")}: <strong>{w.accuracy}%</strong> ({w.correct}/{w.total})
                </div>
              ))}
            </div>
          </div>
        )}

        {(result.optional_writing_test || result.optional_speaking_test) && (
          <div className="p-4 rounded-2xl bg-sky-50/70 border border-sky-200/80 space-y-3">
            <div>
              <h3 className="text-sm font-black text-sky-950 flex items-center gap-1.5">
                <Award className="w-4 h-4 text-sky-700" />
                <span>Tùy chọn: Đo thêm Writing &amp; Speaking (AI chấm)</span>
              </h3>
              <p className="text-xs text-sky-900/80 mt-0.5">
                Hoàn thành thêm 1 bài Writing hoặc Speaking để hoàn thiện đủ 4 kỹ năng cho điểm Overall.
              </p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {result.optional_writing_test && (
                <Link
                  href={result.optional_writing_test.url}
                  className="p-3.5 rounded-xl bg-white border border-sky-200 hover:border-[#932120] transition-colors flex items-center justify-between gap-2"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <PenTool className="w-4 h-4 text-blue-600 shrink-0" />
                    <div className="min-w-0">
                      <div className="text-xs font-bold text-zinc-900 truncate">{result.optional_writing_test.title}</div>
                      <div className="text-[11px] text-zinc-500">Writing AI • ~{result.optional_writing_test.duration_minutes} phút</div>
                    </div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-zinc-400 shrink-0" />
                </Link>
              )}
              {result.optional_speaking_test && (
                <Link
                  href={result.optional_speaking_test.url}
                  className="p-3.5 rounded-xl bg-white border border-sky-200 hover:border-[#932120] transition-colors flex items-center justify-between gap-2"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <Mic className="w-4 h-4 text-rose-600 shrink-0" />
                    <div className="min-w-0">
                      <div className="text-xs font-bold text-zinc-900 truncate">{result.optional_speaking_test.title}</div>
                      <div className="text-[11px] text-zinc-500">Speaking AI • ~{result.optional_speaking_test.duration_minutes} phút</div>
                    </div>
                  </div>
                  <ArrowRight className="w-4 h-4 text-zinc-400 shrink-0" />
                </Link>
              )}
            </div>
          </div>
        )}

        <div className="flex justify-end pt-2 border-t border-zinc-100">
          <Link
            href="/learning-profile?tab=overview"
            onClick={() => { if (!profileTourDone) startTour(PROFILE_TOUR_ID); }}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-[#932120] hover:bg-[#7a1a19] text-white text-sm font-bold shadow-xs transition-colors"
          >
            <Compass className="w-4 h-4" />
            <span>Xem Lộ Trình Cá Nhân Mới</span>
          </Link>
        </div>
      </div>
    </div>
  );
}
