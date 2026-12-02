"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { isAxiosError } from "axios";
import { getAttemptDetail } from "@/services/student-test-practice";
import { ATTEMPT_DETAIL_KEY, REVIEW_STALE_TIME_MS } from "@/lib/attempt-query-keys";
import type { CleanReadingKeywordMapping, CleanReadingQuestion } from "@/types/reading-result-detail";
import { extractKeywordsFromExplanation, extractSentenceForBlank } from "@/lib/explanation-parser";

export interface DetailPassage {
  passage_number: number;
  title: string;
  content: string;
}

export interface DetailExerciseGroup {
  id?: string | number;
  passage_number: number;
  title: string;
  content: string;
  template?: string;
  optionsPool?: { key: string; text: string }[] | null;
  question_start?: number;
  question_end?: number;
  questions?: CleanReadingQuestion[];
}

export interface AttemptDetailData {
  title: string;
  overall_band: number | null; // null khi chưa đủ 40 câu (BR-03)
  correct_count: number;
  passages: DetailPassage[];
  questions: CleanReadingQuestion[];
  exercise_groups: DetailExerciseGroup[];
}

interface RawDetailQuestion {
  id: string | number;
  number: number;
  prompt?: string;
  options?: { key: string; text: string }[];
  user_answer?: string;
  correct_answer?: string;
  is_correct?: boolean;
  explanation_4_steps?: string;
  evidence_text?: string;
  keywords_mapping?: CleanReadingKeywordMapping[];
}

interface RawDetailGroup {
  id?: string | number;
  question_type?: number | string;
  instructions?: string;
  content?: {
    template?: string;
    options_pool?: { key: string; text: string }[];
  };
  questions?: RawDetailQuestion[];
}

interface RawDetailSection {
  order_no?: number;
  title?: string;
  passage_text?: string;
  question_groups?: RawDetailGroup[];
}

interface RawReadingDetailDto {
  title?: string;
  overall_band?: number | null;
  correct_count?: number;
  sections?: RawDetailSection[];
}

export function useAttemptDetail(attemptId?: string) {
  const query = useQuery<RawReadingDetailDto | null>({
    queryKey: ATTEMPT_DETAIL_KEY(attemptId),
    queryFn: () => getAttemptDetail(attemptId!),
    enabled: Boolean(attemptId),
    staleTime: REVIEW_STALE_TIME_MS,
  });

  const data = useMemo<AttemptDetailData | null>(() => {
    const res = query.data;
    if (!res || !Array.isArray(res.sections) || res.sections.length === 0) return null;

    const sections = res.sections;
    const passages: DetailPassage[] = sections.map((s, idx) => ({
      passage_number: s.order_no || idx + 1,
      title: s.title || `Passage ${idx + 1}`,
      content: s.passage_text || "",
    }));

    const exercise_groups: DetailExerciseGroup[] = sections.flatMap((s, sIdx) =>
      (s.question_groups || []).map((g, gIdx) => {
        const templateText = g.content?.template || "";
        const groupQuestions: CleanReadingQuestion[] = (g.questions || []).map((q) => {
          const pText =
            q.prompt &&
            !q.prompt.toLowerCase().startsWith("question") &&
            !q.prompt.toLowerCase().startsWith("câu")
              ? q.prompt
              : extractSentenceForBlank(templateText, q.number) || q.prompt || `Câu ${q.number}`;

          const keywords =
            q.keywords_mapping && q.keywords_mapping.length > 0
              ? q.keywords_mapping
              : extractKeywordsFromExplanation(q.explanation_4_steps);

          return {
            id: q.id,
            group_id: g.id,
            question_number: q.number,
            passage_number: s.order_no || sIdx + 1,
            question_type: g.question_type || 1,
            prompt: pText,
            options: Array.isArray(q.options) ? q.options : [],
            user_answer: q.user_answer || "",
            correct_answer: q.correct_answer || "",
            is_correct: Boolean(q.is_correct),
            explanation_4_steps: q.explanation_4_steps || "",
            evidence_text: q.evidence_text || "",
            keywords_mapping: keywords,
          };
        });

        const qNums = groupQuestions.map((q) => q.question_number);
        const qStart = qNums.length > 0 ? Math.min(...qNums) : undefined;
        const qEnd = qNums.length > 0 ? Math.max(...qNums) : undefined;

        return {
          id: String(g.id || `g_${sIdx}_${gIdx}`),
          passage_number: s.order_no || sIdx + 1,
          title:
            g.instructions ||
            (qStart && qEnd
              ? `Questions ${qStart}-${qEnd}`
              : `Questions in Section ${s.order_no || sIdx + 1}`),
          content: templateText || g.instructions || "",
          template: templateText || undefined,
          optionsPool: Array.isArray(g.content?.options_pool) ? g.content.options_pool : null,
          question_start: qStart,
          question_end: qEnd,
          questions: groupQuestions,
        };
      })
    );

    exercise_groups.sort((a, b) => (a.question_start ?? 0) - (b.question_start ?? 0));
    const questions: CleanReadingQuestion[] = exercise_groups.flatMap((eg) => eg.questions || []);

    return {
      title: res.title || "IELTS Reading Test",
      overall_band: res.overall_band == null ? null : Number(res.overall_band),
      correct_count: Number(res.correct_count || 0),
      passages,
      questions,
      exercise_groups,
    };
  }, [query.data]);

  const loading = Boolean(attemptId) && query.isPending && !data;

  const error = useMemo<string | null>(() => {
    if (!attemptId) {
      return "Không tìm thấy mã bài làm (attemptId). Vui lòng mở lại từ Lịch sử làm bài.";
    }
    if (query.error) {
      const detail = isAxiosError(query.error)
        ? (query.error.response?.data as { detail?: string } | undefined)?.detail
        : undefined;
      return detail || "Không thể tải chi tiết bài làm Reading. Vui lòng thử lại sau.";
    }
    if (!query.isPending && !data) {
      return "Không tìm thấy dữ liệu bài làm Reading.";
    }
    return null;
  }, [attemptId, query.error, query.isPending, data]);

  return { data, loading, error };
}
