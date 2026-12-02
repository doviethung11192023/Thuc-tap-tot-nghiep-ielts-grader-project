"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { isAxiosError } from "axios";
import { getAttemptDetail } from "@/services/student-test-practice";
import { ATTEMPT_DETAIL_KEY, REVIEW_STALE_TIME_MS } from "@/lib/attempt-query-keys";
import type {
  CleanListeningTestData,
  CleanListeningSection,
  CleanListeningExerciseGroup,
  CleanListeningQuestion,
  CleanListeningUtterance,
  CleanListeningTaskFormatResult,
  CleanListeningKeywordMapping,
} from "@/types/listening-result-detail";
import {
  extractKeywordsFromExplanation,
  extractQuestionContextFromExplanation,
  extractSentenceForBlank,
} from "@/lib/explanation-parser";

interface RawListeningQuestion {
  id: number | string;
  number: number;
  prompt?: string;
  options?: { key: string; text: string }[];
  user_answer?: string;
  correct_answer?: string;
  is_correct?: boolean;
  explanation_4_steps?: string;
  evidence_text?: string;
  keywords_mapping?: CleanListeningKeywordMapping[];
}

interface RawListeningGroup {
  id?: number | string;
  question_type?: number | string;
  instructions?: string;
  image_key?: string;
  content?: {
    template?: string;
    options_pool?: { key: string; text: string }[];
    diagram_image_url?: string;
    table_data?: unknown[][];
  };
  questions?: RawListeningQuestion[];
}

interface RawListeningSection {
  order_no?: number;
  title?: string;
  audio_key?: string;
  duration_seconds?: number;
  transcript?: string;
  passage_text?: string;
  question_groups?: RawListeningGroup[];
}

interface RawListeningDetailDto {
  test_id?: string;
  title?: string;
  overall_band?: number | null;
  correct_count?: number;
  time_spent_sec?: number;
  submitted_at?: string;
  task_formats_result?: CleanListeningTaskFormatResult[];
  sections?: RawListeningSection[];
}

function resolveListeningPrompt(rawPrompt: string | undefined, template: string, q: RawListeningQuestion): string {
  const clean = (rawPrompt || "").trim();
  const isGeneric = !clean || /^(?:question|câu)\s*\d*[:.\s]*$/i.test(clean);
  if (!isGeneric) return clean;
  const fromTemplate = extractSentenceForBlank(template, q.number);
  const bareToken = `{{${q.number}}}`;
  if (fromTemplate && fromTemplate.trim() !== bareToken) return fromTemplate;
  const fromExpl = extractQuestionContextFromExplanation(q.explanation_4_steps);
  if (fromExpl) return fromExpl;
  return clean || `Question ${q.number}`;
}

function parseUtterances(passageText?: string): CleanListeningUtterance[] {
  if (!passageText) return [];
  try {
    if (passageText.trim().startsWith("{")) {
      const parsed = JSON.parse(passageText) as {
        transcripts?: Array<{ timestamp?: string; speaker?: string; role?: string; text?: string }>;
      };
      if (Array.isArray(parsed.transcripts)) {
        return parsed.transcripts.map((t, idx) => {
          const parts = (t.timestamp || "00:00").split(":");
          const secs = parseInt(parts[0] || "0", 10) * 60 + parseInt(parts[1] || "0", 10);
          const speakerName = String(t.speaker || "Narrator").trim();
          const rawRole = String(t.role || "").trim();
          return {
            id: idx + 1,
            speaker_id: idx + 1,
            speaker_name: speakerName,
            role: rawRole && rawRole.toLowerCase() !== speakerName.toLowerCase() ? rawRole : "",
            text: t.text || "",
            start_timestamp: secs * 1000,
            end_timestamp: (secs + 10) * 1000,
            start_seconds: secs,
            time_formatted: t.timestamp || "00:00",
          };
        });
      }
    }
  } catch (err) {
    console.warn("Could not parse transcripts JSON:", err);
  }
  return [];
}

export function useAttemptListeningDetail(attemptId?: string) {
  const query = useQuery<RawListeningDetailDto | null>({
    queryKey: ATTEMPT_DETAIL_KEY(attemptId),
    queryFn: () => getAttemptDetail(attemptId!),
    enabled: Boolean(attemptId),
    staleTime: REVIEW_STALE_TIME_MS,
  });

  const data = useMemo<CleanListeningTestData | null>(() => {
    const res = query.data;
    if (!res || !Array.isArray(res.sections) || res.sections.length === 0) return null;

    const rawSections = res.sections;
    const sections: CleanListeningSection[] = rawSections.map((s, idx) => ({
      section_number: s.order_no || idx + 1,
      title: s.title || `Part ${idx + 1}`,
      audio_url: s.audio_key || "",
      playtime_string: "07:30",
      duration_seconds: s.duration_seconds || 450,
      transcript_utterances: parseUtterances(s.transcript || s.passage_text),
    }));

    const exercise_groups: CleanListeningExerciseGroup[] = rawSections.flatMap((s, sIdx) =>
      (s.question_groups || []).map((g, gIdx) => {
        const templateText = g.content?.template || "";
        const qNums = (g.questions || []).map((q) => Number(q.number)).filter(Boolean);
        const qStart = qNums.length > 0 ? Math.min(...qNums) : gIdx * 10 + 1;
        const qEnd = qNums.length > 0 ? Math.max(...qNums) : gIdx * 10 + 10;
        return {
          id: g.id || sIdx * 10 + gIdx + 1,
          section_number: s.order_no || sIdx + 1,
          type: g.question_type || 1,
          title: g.instructions || `Questions ${qStart} - ${qEnd}`,
          content: templateText || g.instructions || "",
          template: templateText || undefined,
          options_pool: g.content?.options_pool || undefined,
          diagram_image_url: g.content?.diagram_image_url || g.image_key || undefined,
          table_data: (g.content?.table_data as string[][] | undefined) || undefined,
          question_start: qStart,
          question_end: qEnd,
        };
      })
    );

    const allQuestions: CleanListeningQuestion[] = rawSections.flatMap((s, sIdx) =>
      (s.question_groups || []).flatMap((g) =>
        (g.questions || []).map((q) => ({
          id: q.id,
          question_number: q.number,
          section_number: s.order_no || sIdx + 1,
          question_type: g.question_type || 1,
          prompt: resolveListeningPrompt(q.prompt, g.content?.template || "", q),
          options: Array.isArray(q.options) ? q.options : [],
          user_answer: q.user_answer || "",
          correct_answer: q.correct_answer || "",
          is_correct: Boolean(q.is_correct),
          explanation_4_steps: q.explanation_4_steps || "",
          evidence_text: q.evidence_text || "",
          keywords_mapping:
            q.keywords_mapping && q.keywords_mapping.length > 0
              ? q.keywords_mapping
              : extractKeywordsFromExplanation(q.explanation_4_steps),
        }))
      )
    );
    allQuestions.sort((a, b) => a.question_number - b.question_number);

    return {
      test_id: res.test_id || "",
      slug: res.test_id || "listening-test",
      title: res.title || "IELTS Listening Test",
      overall_band: res.overall_band == null ? null : Number(res.overall_band),
      correct_count: Number(res.correct_count || 0),
      total_questions: allQuestions.length,
      time_spent: res.time_spent_sec ? `${Math.round(res.time_spent_sec / 60)} phút` : "—",
      submitted_at: res.submitted_at || "",
      task_formats_result: Array.isArray(res.task_formats_result) ? res.task_formats_result : [],
      sections,
      exercise_groups,
      questions: allQuestions,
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
      return detail || "Không thể tải chi tiết bài làm Listening. Vui lòng thử lại sau.";
    }
    if (!query.isPending && !data) {
      return "Không tìm thấy dữ liệu bài làm Listening.";
    }
    return null;
  }, [attemptId, query.error, query.isPending, data]);

  return { data, loading, error };
}
