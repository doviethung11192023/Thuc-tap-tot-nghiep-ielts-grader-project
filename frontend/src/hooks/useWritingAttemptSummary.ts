"use client";

import type { AiRegradeStatus } from "@/components/exam/summary/ai-appeal-button";
import { useCallback, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { getAttemptSummary } from "@/services/student-test-practice";
import { ATTEMPT_SUMMARY_KEY, REVIEW_STALE_TIME_MS } from "@/lib/attempt-query-keys";

// Shape of `data.writing` returned by GET /api/v1/test-practice/attempts/{id}/summary
export interface WritingTaskSummary {
  task: "task1" | "task2" | string;
  task_no?: number;
  essay_id: string;
  status: "pending" | "evaluating" | "completed" | "failed" | "not_attempted" | string;
  word_count: number;
  content?: string;
  task_prompt?: string;
  chart_image_url?: string | null;
  prompt_category?: string | null;
  min_words?: number;
  scores: {
    overall_band: number;
    task_response: number;
    coherence_cohesion: number;
    lexical_resource: number;
    grammatical_range_and_accuracy: number;
  } | null;
  task_subtype: string | null;
  strengths: string[];
  areas_to_improve: string[];
}

export interface WritingAttemptSummary {
  title: string;
  status: string;
  mode?: string;   // "mock": đề không làm lại được
  overallBand: number;
  submittedAt?: string;
  gradingDone: boolean;
  /** AI chấm lỗi (grading_failed): Admin chạy lại, bài làm vẫn được lưu */
  gradingFailed: boolean;
  evaluatorType?: "ai" | "expert" | string | null;
  evaluationStatus?: string | null;
  expertFeedback?: string | null;
  expertReviewStatus?: string | null;
  expertReviewDueAt?: string | null;
  aiEvaluation?: { overall_band: number } | null;
  expertReview?: { overall_band: number; feedback?: string | null } | null;
  /** Còn được AI chấm lại / phúc khảo không (tối đa 2 lần AI chấm xong mỗi bài) */
  aiRegrade?: AiRegradeStatus | null;
  tasks: WritingTaskSummary[];
}

interface RawWritingSummaryResponse {
  title?: string;
  status?: string;
  mode?: string;
  overall_band?: number | null;
  submitted_at?: string;
  evaluator_type?: string | null;
  evaluation_status?: string | null;
  expert_feedback?: string | null;
  expert_review_status?: string | null;
  expert_review_due_at?: string | null;
  ai_evaluation?: { overall_band: number } | null;
  expert_review?: { overall_band: number; feedback?: string | null } | null;
  ai_regrade?: AiRegradeStatus | null;
  writing?: {
    grading_done?: boolean;
    evaluator_type?: string | null;
    expert_feedback?: string | null;
    tasks?: WritingTaskSummary[];
  };
}

const POLL_INTERVAL_MS = 5000;

function mapWritingSummary(res: RawWritingSummaryResponse): WritingAttemptSummary {
  const writing = res?.writing ?? { grading_done: false, tasks: [] };
  return {
    title: res?.title ?? "",
    status: res?.status ?? "",
    mode: res?.mode,
    overallBand: Number(res?.overall_band ?? 0),
    submittedAt: res?.submitted_at,
    gradingDone: Boolean(writing.grading_done) && res?.status !== "grading",
    gradingFailed: res?.status === "grading_failed",
    evaluatorType: writing.evaluator_type ?? res?.evaluator_type ?? null,
    evaluationStatus: res?.evaluation_status ?? null,
    expertFeedback: writing.expert_feedback ?? res?.expert_feedback ?? null,
    expertReviewStatus: res?.expert_review_status ?? null,
    expertReviewDueAt: res?.expert_review_due_at ?? null,
    aiEvaluation: res?.ai_evaluation ?? null,
    expertReview: res?.expert_review ?? null,
    aiRegrade: res?.ai_regrade ?? null,
    tasks: writing.tasks ?? [],
  };
}

/**
 * Loads the Writing attempt summary with React Query cache and keeps polling
 * only while AI grading is still in progress.
 */
export function useWritingAttemptSummary(attemptId?: string) {
  const query = useQuery<RawWritingSummaryResponse>({
    queryKey: ATTEMPT_SUMMARY_KEY(attemptId),
    queryFn: () => getAttemptSummary(attemptId!),
    enabled: Boolean(attemptId),
    staleTime: REVIEW_STALE_TIME_MS,
    refetchInterval: (q) => {
      const raw = q.state.data;
      if (!raw) return false;
      const mapped = mapWritingSummary(raw);
      return mapped.gradingDone ? false : POLL_INTERVAL_MS;
    },
  });

  const data = useMemo(
    () => (query.data ? mapWritingSummary(query.data) : null),
    [query.data]
  );

  const error = query.error ? "Không tải được kết quả chấm. Đang thử lại..." : null;
  const isLoading = Boolean(attemptId) && !data && query.isPending;

  const reload = useCallback(() => {
    void query.refetch();
  }, [query]);

  return { data, isLoading, error, reload };
}
