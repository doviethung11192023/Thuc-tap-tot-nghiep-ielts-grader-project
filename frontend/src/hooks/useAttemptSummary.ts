"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { isAxiosError } from "axios";
import { getAttemptSummary } from "@/services/student-test-practice";
import { ATTEMPT_SUMMARY_KEY, REVIEW_STALE_TIME_MS } from "@/lib/attempt-query-keys";
import type { CleanTaskFormatResult } from "@/types/reading-result-detail";

export interface CleanSummaryData {
  title: string;
  overall_band: number | null; // null: chưa đủ 40 câu nên không quy ra band (BR-03)
  correct_count: number;
  total_questions: number;
  time_spent: string;
  submitted_at: string;
  task_formats_result: CleanTaskFormatResult[];
  mode?: string;   // "mock": đề không làm lại được (Mock chọn ngẫu nhiên, không lặp đề)
}

interface RawAttemptSummaryDto {
  title?: string;
  mode?: string;
  overall_band?: number | null;
  correct_count?: number;
  total_questions?: number;
  time_spent_sec?: number;
  submitted_at?: string;
  task_formats_result?: CleanTaskFormatResult[];
}

function formatSubmittedDate(dateStr?: string): string {
  if (!dateStr) return "—";
  try {
    const d = new Date(dateStr);
    if (!isNaN(d.getTime())) {
      const hours = d.getHours().toString().padStart(2, "0");
      const mins = d.getMinutes().toString().padStart(2, "0");
      const day = d.getDate().toString().padStart(2, "0");
      const month = (d.getMonth() + 1).toString().padStart(2, "0");
      const year = d.getFullYear();
      return `${hours}:${mins} ${day}/${month}/${year}`;
    }
  } catch (err) {
    console.warn("Date format error:", err);
  }
  return dateStr;
}

export function useAttemptSummary(attemptId: string | undefined, skill: string) {
  const query = useQuery<RawAttemptSummaryDto | null>({
    queryKey: ATTEMPT_SUMMARY_KEY(attemptId),
    queryFn: () => getAttemptSummary(attemptId!),
    enabled: Boolean(attemptId),
    staleTime: REVIEW_STALE_TIME_MS,
  });

  const data = useMemo<CleanSummaryData | null>(() => {
    const res = query.data;
    if (!res) return null;
    return {
      title: res.title || `IELTS ${skill === "reading" ? "Reading" : "Listening"} Test`,
      mode: res.mode,
      overall_band: res.overall_band == null ? null : Number(res.overall_band),
      correct_count: Number(res.correct_count ?? 0),
      total_questions: Number(res.total_questions || 0),
      time_spent: res.time_spent_sec ? `${Math.round(res.time_spent_sec / 60)} phút` : "—",
      submitted_at: formatSubmittedDate(res.submitted_at),
      task_formats_result: Array.isArray(res.task_formats_result) ? res.task_formats_result : [],
    };
  }, [query.data, skill]);

  const loading = Boolean(attemptId) && query.isPending && !data;

  const error = useMemo<string | null>(() => {
    if (!attemptId) {
      return "Không tìm thấy mã bài làm (attemptId). Vui lòng mở lại từ Lịch sử làm bài.";
    }
    if (query.error) {
      const detail = isAxiosError(query.error)
        ? (query.error.response?.data as { detail?: string } | undefined)?.detail
        : undefined;
      return detail || "Không thể tải bảng điểm bài làm. Vui lòng thử lại sau.";
    }
    if (!query.isPending && !data) {
      return "Không tìm thấy bảng điểm cho bài làm này.";
    }
    return null;
  }, [attemptId, query.error, query.isPending, data]);

  return { data, loading, error };
}
