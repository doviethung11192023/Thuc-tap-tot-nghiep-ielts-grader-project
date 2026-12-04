"use client";

import React from "react";
import Link from "next/link";
import { ArrowRight, FileText } from "lucide-react";
import type { RecentSubmissionItem } from "@/types/learning-profile";

interface RecentSubmissionsListProps {
  submissions?: RecentSubmissionItem[];
}

const STATUS_LABELS: Record<string, string> = {
  scored: "Đã chấm",
  completed: "Đã chấm",
  in_progress: "Đang làm",
  grading_failed: "Lỗi chấm",
  failed: "Lỗi chấm",
  waiting_expert: "Chờ C.Gia",
  pending: "Đang chấm",
  submitted: "Đang chấm",
  grading: "Đang chấm",
};

const SKILL_BADGES: Record<string, { label: string; cls: string }> = {
  listening: { label: "Listening", cls: "bg-amber-50 text-amber-800 border-amber-200/70" },
  reading: { label: "Reading", cls: "bg-emerald-50 text-emerald-700 border-emerald-200/70" },
  writing: { label: "Writing", cls: "bg-blue-50 text-blue-700 border-blue-200/70" },
  speaking: { label: "Speaking", cls: "bg-rose-50 text-rose-700 border-rose-200/70" },
};

export function RecentSubmissionsList({ submissions = [] }: RecentSubmissionsListProps) {
  return (
    <div className="bg-white rounded-3xl border border-zinc-200/90 shadow-2xs overflow-hidden w-full">
      <div className="p-5 sm:p-6 border-b border-zinc-200/80 flex justify-between items-center">
        <div>
          <h3 className="font-black text-zinc-900 text-sm tracking-tight">Bài làm gần đây</h3>
          <p className="text-xs text-zinc-500 mt-0.5">Lịch sử bài thi thử và luyện tập gần nhất</p>
        </div>
        <Link
          href="/test-practice/history"
          className="text-xs font-bold text-[#932120] hover:text-[#7a1a19] flex items-center gap-1 transition-colors"
        >
          <span>Xem tất cả</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      <div className="divide-y divide-zinc-100">
        {submissions.length === 0 ? (
          <div className="py-12 px-6 text-center text-zinc-500">
            <FileText className="w-8 h-8 mx-auto text-zinc-300 mb-2" />
            <p className="text-xs font-semibold">Chưa có bài thi nào gần đây.</p>
            <Link href="/test-practice" className="text-xs text-[#932120] font-bold hover:underline mt-1 inline-block">
              Bắt đầu luyện tập ngay &rarr;
            </Link>
          </div>
        ) : (
          submissions.map((item) => {
            const skillKey = (item.skill || "").toLowerCase();
            const skillBadge = SKILL_BADGES[skillKey] ?? {
              label: "Test Practice",
              cls: "bg-emerald-50 text-emerald-700 border-emerald-200/60",
            };
            const hasRawScore =
              item.raw_score !== null &&
              item.raw_score !== undefined &&
              (item.total_questions ?? 0) > 0;

            return (
              <div
                key={item.id}
                className="p-4 sm:px-6 hover:bg-zinc-50/60 transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`px-2 py-0.5 rounded-md text-[10px] font-black uppercase tracking-wider border ${skillBadge.cls}`}
                    >
                      {skillBadge.label}
                    </span>
                    {item.mode === "mock" && (
                      <span className="px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-zinc-100 text-zinc-700 border border-zinc-200">
                        Thi thử
                      </span>
                    )}
                    <h4 className="text-xs sm:text-sm font-bold text-zinc-900 truncate" title={item.title}>
                      {item.title}
                    </h4>
                  </div>
                  <div className="mt-1 flex items-center gap-3 text-[11px] text-zinc-500">
                    <span>{item.date}</span>
                    <span
                      className={`px-2 py-0.5 rounded font-bold uppercase tracking-wider text-[10px] ${
                        item.status === "completed" || item.status === "scored"
                          ? "bg-emerald-100 text-emerald-800"
                          : item.status === "failed" || item.status === "grading_failed"
                          ? "bg-rose-100 text-rose-800"
                          : item.status === "in_progress"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-blue-100 text-blue-800"
                      }`}
                    >
                      {STATUS_LABELS[item.status] || item.status}
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-between sm:justify-end gap-4 shrink-0">
                  <div className="text-right">
                    {item.band !== null ? (
                      <>
                        <div className="text-base sm:text-lg font-black text-[#932120] tabular-nums">
                          {item.band.toFixed(1)}
                        </div>
                        <div className="text-[10px] uppercase font-bold text-zinc-400">
                          {hasRawScore ? `${item.raw_score}/${item.total_questions} câu` : "Band"}
                        </div>
                      </>
                    ) : hasRawScore ? (
                      <>
                        <div className="text-base sm:text-lg font-black text-[#932120] tabular-nums">
                          {item.raw_score}/{item.total_questions}
                        </div>
                        <div className="text-[10px] uppercase font-bold text-zinc-400">Câu đúng</div>
                      </>
                    ) : (
                      <>
                        <div className="text-base sm:text-lg font-black text-[#932120]">-</div>
                        <div className="text-[10px] uppercase font-bold text-zinc-400">Band</div>
                      </>
                    )}
                  </div>
                  <Link
                    href={item.link}
                    className="px-3 py-1.5 rounded-xl border border-zinc-200 bg-white hover:bg-zinc-50 hover:border-zinc-300 text-zinc-700 text-xs font-bold transition-all shadow-2xs flex items-center gap-1 cursor-pointer"
                  >
                    <span>Chi tiết</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
