"use client";

import { useCallback, useEffect, useState } from "react";
import { getAttemptSummary } from "@/services/student-test-practice";
import { supabase } from "@/lib/supabase";
import type { AiRegradeStatus } from "@/components/exam/summary/ai-appeal-button";
import type { SpeakingTestSectionPrompt } from "@/components/exam/speaking/speaking-prompt-card";

export interface SpeakingCriterionScore {
  code: "FC" | "LR" | "GRA" | "P";
  name: string;
  band: number;
  comment: string | null;
}

export interface SpeakingPronunciationEvidence {
  band: number;
  reliable: boolean;
  reliability_notes: string[];
  rubric_version: string;
  word_confidence?: number;     // thiếu ở bài chấm bằng rubric provisional-1
  phoneme_usable?: boolean;
  phoneme_accuracy: number;
  clear_word_ratio: number;
  final_consonant_deletions: number;
  th_substitutions: number;
  words_possibly_mispronounced: {
    word: string;
    occurrences?: number;
    accuracy?: number;
    substitutions: string[];
    missing: string[];
  }[];
}

export interface SpeakingOverallReport {
  overall_summary?: string;
  priority_actions?: { focus: string; why: string; practice_activity: string }[];
  seven_day_plan?: { day: number; task: string }[];
}

/** Trần band khi làm thiếu câu (BR-23). max_band null: không bị giới hạn. Bài chấm trước khi có luật: null. */
export interface SpeakingCoverage {
  answered: number;
  total: number;
  max_band: number | null;
  note: string | null;
}

export interface SpeakingAttemptSummary {
  title: string;
  status: string;
  mode: string;
  overall_band: number | null;
  evaluator_type?: string | null;
  expert_review_status?: string | null;
  expert_review_due_at?: string | null;
  ai_evaluation?: { overall_band: number; feedback?: string | null } | null;
  expert_review?: { overall_band: number; feedback?: string | null } | null;
  /** Còn được AI chấm lại / phúc khảo không (tối đa 2 lần AI chấm xong mỗi bài) */
  ai_regrade?: AiRegradeStatus | null;
  test_sections?: SpeakingTestSectionPrompt[];
  speaking: {
    grading_done: boolean;
    criteria: SpeakingCriterionScore[];
    feedback: string | null;
    overall: SpeakingOverallReport | null;
    pronunciation: SpeakingPronunciationEvidence | null;
    speech_metrics: Record<string, number> | null;
    coverage?: SpeakingCoverage | null;
    /** Trần khi âm thanh khớp kém với transcript (BR-24); bài cũ: null. */
    intelligibility?: {
      max_band: number | null;
      note: string | null;
      audio_quality_warning?: string | null;
    } | null;
    /** Trần khi Part 2 quá ngắn hoặc cả bài quá ít từ (BR-25); bài cũ: null. */
    length?: { note: string | null } | null;
    /** Trần FC theo ngắt nghỉ, độ dài cụm nói và độ ngập ngừng (BR-29); bài cũ: null. */
    fluency?: { note: string | null } | null;
    /** Trần LR/GRA khi Whisper nhận dạng từ kém tin cậy (BR-30); bài cũ: null. */
    transcript_trust?: { note: string | null } | null;
  };
}

/** Polling chỉ để dự phòng: Realtime mới là đường báo chính (ADR-02). */
const POLL_INTERVAL_MS = 10_000;

export function useSpeakingAttemptSummary(attemptId?: string) {
  const [data, setData] = useState<SpeakingAttemptSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);

  const reload = useCallback(() => {
    setRefreshTick((t) => t + 1);
  }, []);

  useEffect(() => {
    if (!attemptId) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const load = async () => {
      if (timer) clearTimeout(timer);
      try {
        const next: SpeakingAttemptSummary = await getAttemptSummary(attemptId);
        if (cancelled) return;
        setData(next);
        setError(null);
        if (!next.speaking?.grading_done) timer = setTimeout(load, POLL_INTERVAL_MS);
      } catch (err) {
        if (cancelled) return;
        console.warn("Không tải được kết quả Speaking:", err);
        setError("Không tải được kết quả. Đang thử lại...");
        timer = setTimeout(load, POLL_INTERVAL_MS);
      }
    };

    const channel = supabase
      .channel(`speaking-attempt-${attemptId}`)
      .on(
        "postgres_changes",
        { event: "UPDATE", schema: "public", table: "attempts", filter: `id=eq.${attemptId}` },
        () => void load(),
      )
      .subscribe();

    void load();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
      void supabase.removeChannel(channel);
    };
  }, [attemptId, refreshTick]);

  return { data, error, reload };
}
