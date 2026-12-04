"use client";

import React, { use, useState, useCallback, useEffect, useMemo } from 'react';
import Link from 'next/link';
import { ArrowLeft, Loader2, AlertTriangle, RotateCcw } from 'lucide-react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { WritingPromptChartCard } from '@/components/workspace/WritingPromptChartCard';
import { EssayHighlighter, HighlightLegend } from '@/components/workspace/EssayHighlighter';
import { ScoreSidebar, CriterionTab } from '@/components/workspace/ScoreSidebar';
import { InlineAnnotation } from '@/types';
import { getEssayResults } from '@/services/essays';
import { getAttemptSummary, retryAiGrading } from '@/services/student-test-practice';
import { ATTEMPT_SUMMARY_KEY, ESSAY_RESULT_KEY, REVIEW_STALE_TIME_MS } from '@/lib/attempt-query-keys';
import { mapApiResultToGradingResult } from '@/lib/adapters';
import { GuideHeaderTrigger } from '@/components/guide/GuideHeaderTrigger';

export default function ResultsPage({ params }: { params: Promise<{ essayId: string }> }) {
  const { essayId } = use(params);
  const queryClient = useQueryClient();

  const [activeCriterion, setActiveCriterion] = useState<CriterionTab>("OVERALL");
  const [activeAnnotationId, setActiveAnnotationId] = useState<string | null>(null);
  const [activeTypes, setActiveTypes] = useState<string[]>(['error', 'logic_issue', 'upgrade', 'strength']);
  const [retryingAi, setRetryingAi] = useState(false);

  const { data: resData, isLoading: loading, error: queryError, refetch } = useQuery({
    queryKey: ESSAY_RESULT_KEY(essayId),
    queryFn: () => getEssayResults(essayId),
    staleTime: REVIEW_STALE_TIME_MS,
    retry: 1,
    refetchInterval: (query) => {
      const d = query.state.data;
      if (!d || d.result) return false;
      const st = String(d.essay?.status || "").toLowerCase();
      return st === "failed" || st === "grading_failed" ? false : 5000;
    },
  });

  const result = useMemo(
    () => (resData?.result ? mapApiResultToGradingResult(resData) : null),
    [resData]
  );
  const error = queryError ? "Không thể tải kết quả. Vui lòng thử lại sau." : null;

  const essayMeta = resData?.essay;
  const headerTestId = result?.test_id ?? essayMeta?.test_id ?? null;
  const headerAttemptId = result?.attempt_id ?? essayMeta?.attempt_id ?? null;
  const headerTestTitle = result?.test_title ?? essayMeta?.test_title ?? null;
  const headerTaskNo = result?.task_no ?? (essayMeta?.task_no === 1 || essayMeta?.task_type === "task1" ? 1 : 2);
  const headerWordCount = result?.word_count ?? essayMeta?.word_count;
  const headerMinWords = result?.min_words ?? essayMeta?.min_words ?? (headerTaskNo === 1 ? 150 : 250);
  const siblings = useMemo(
    () => result?.sibling_essays ?? resData?.sibling_essays ?? [],
    [result?.sibling_essays, resData?.sibling_essays]
  );

  useEffect(() => {
    siblings.forEach((sib) => {
      if (sib.essay_id && sib.essay_id !== essayId) {
        queryClient.prefetchQuery({
          queryKey: ESSAY_RESULT_KEY(sib.essay_id),
          queryFn: () => getEssayResults(sib.essay_id),
          staleTime: REVIEW_STALE_TIME_MS,
        });
      }
    });
    if (headerAttemptId) {
      queryClient.prefetchQuery({
        queryKey: ATTEMPT_SUMMARY_KEY(headerAttemptId),
        queryFn: () => getAttemptSummary(headerAttemptId),
        staleTime: REVIEW_STALE_TIME_MS,
      });
    }
  }, [siblings, headerAttemptId, essayId, queryClient]);

  const handleAnnotationClick = useCallback((ann: InlineAnnotation) => {
    setActiveCriterion(ann.category);
    setActiveAnnotationId(ann.id);
  }, []);

  const backHref = headerTestId && headerAttemptId
    ? `/test-practice/writing/${headerTestId}/summary?attemptId=${headerAttemptId}`
    : "/test-practice";
  const isExpertOfficial = result?.evaluator_type === "expert" || Boolean(result?.is_score_overridden);

  const handleRetryAi = async () => {
    if (!headerAttemptId || retryingAi) return;
    try {
      setRetryingAi(true);
      await retryAiGrading(headerAttemptId);
      siblings.forEach((s) => {
        if (s.essay_id) queryClient.invalidateQueries({ queryKey: ESSAY_RESULT_KEY(s.essay_id) });
      });
      queryClient.invalidateQueries({ queryKey: ESSAY_RESULT_KEY(essayId) });
      toast.success("Đã đưa bài viết vào hàng đợi AI chấm lại!");
      await refetch();
    } catch {
      toast.error("Chưa gửi được yêu cầu chấm lại. Vui lòng thử lại sau.");
    } finally {
      setRetryingAi(false);
    }
  };

  const rawEssayStatus = String(essayMeta?.status || "").toLowerCase();
  const isPendingGrading =
    !result &&
    !["failed", "grading_failed"].includes(rawEssayStatus) &&
    ["queued", "grading", "pending", "submitted"].includes(rawEssayStatus);

  return (
    <div className="h-full min-h-0 p-4 sm:p-5 flex flex-col overflow-y-auto lg:overflow-hidden">
      <div className="mb-4 shrink-0 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-3 sm:gap-4">
          <Link
            href={backHref}
            aria-label="Quay lại trang tổng kết bài thi"
            className="min-w-[44px] min-h-[44px] flex items-center justify-center bg-white border border-zinc-200 rounded-full hover:bg-zinc-50 text-zinc-700 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
          >
            <ArrowLeft className="w-5 h-5" aria-hidden="true" />
          </Link>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-lg sm:text-xl font-bold text-zinc-900">
                {headerTestTitle || `Chi tiết kết quả (Bài #${essayId.split('-')[0]})`}
              </h1>
              {resData && (
                <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-[#932120]/10 text-[#932120] border border-[#932120]/20">
                  Task {headerTaskNo}
                </span>
              )}
              {result && (
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-bold border ${
                    isExpertOfficial
                      ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                      : "bg-teal-50 text-teal-800 border-teal-200"
                  }`}
                >
                  {isExpertOfficial ? "Chuyên gia chấm chính thức" : "AI IELTS Grader"}
                </span>
              )}
            </div>
            {resData && headerWordCount !== undefined && (
              <p className="text-xs sm:text-sm text-zinc-600 mt-0.5">
                Độ dài bài viết: <strong className="text-zinc-900">{headerWordCount} từ</strong> (Chuẩn ≥ {headerMinWords} từ)
              </p>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {siblings.length > 1 && (
            <nav aria-label="Chuyển đổi bài viết Task 1 và Task 2" className="flex items-center gap-2 shrink-0">
              {siblings.map((s) => {
                const isCurrent = s.essay_id === essayId;
                return (
                  <Link
                    key={s.essay_id}
                    href={`/results/${s.essay_id}`}
                    className={`min-h-[44px] px-4 rounded-xl text-xs font-bold inline-flex items-center justify-center border transition-colors ${
                      isCurrent
                        ? "bg-[#932120] text-white border-[#932120] shadow-xs"
                        : "bg-white text-zinc-700 border-zinc-200 hover:bg-zinc-50"
                    }`}
                  >
                    Task {s.task_no} ({s.word_count} từ)
                  </Link>
                );
              })}
            </nav>
          )}
          <GuideHeaderTrigger compact />
        </div>
      </div>

      <div className="flex-1 lg:min-h-0 flex flex-col lg:flex-row lg:overflow-hidden bg-white border border-zinc-200 rounded-2xl shadow-sm relative">
        {loading && (
          <div className="absolute inset-0 z-50 bg-white/80 flex items-center justify-center flex-col gap-4">
            <Loader2 className="w-8 h-8 text-[#932120] animate-spin" />
            <p className="text-zinc-600 font-medium">Đang tải kết quả...</p>
          </div>
        )}

        {error && !loading && (
          <div className="absolute inset-0 z-50 bg-white flex items-center justify-center flex-col gap-4 p-6 text-center">
            <p className="text-red-600 font-medium">{error}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="min-h-[44px] px-5 py-2 bg-[#932120] text-white rounded-xl text-sm font-bold hover:bg-red-800 transition-colors"
            >
              Thử lại
            </button>
          </div>
        )}

        {!loading && !error && resData && !result && (
          <div className="flex-1 flex items-center justify-center p-8 text-center">
            <div className="max-w-md space-y-4">
              {isPendingGrading ? (
                <>
                  <Loader2 className="w-9 h-9 text-[#932120] animate-spin mx-auto" />
                  <h2 className="text-base font-bold text-zinc-900">
                    AI đang chấm bài viết Task {headerTaskNo}...
                  </h2>
                  <p className="text-sm text-zinc-600">
                    Hệ thống đang phân tích và tổng hợp nhận xét. Trang sẽ tự động cập nhật sau vài giây.
                  </p>
                </>
              ) : (
                <>
                  <div className="w-12 h-12 rounded-full bg-amber-50 border border-amber-200 text-amber-600 flex items-center justify-center mx-auto">
                    <AlertTriangle className="w-6 h-6" />
                  </div>
                  <h2 className="text-base font-bold text-zinc-900">
                    Bài Task {headerTaskNo} chưa có kết quả chấm AI
                  </h2>
                  <p className="text-sm text-zinc-600">
                    Quá trình chấm AI cho bài viết này đã bị gián đoạn trước đó. Bạn có thể bấm chấm lại hoặc xem Task khác.
                  </p>
                  <div className="flex flex-wrap items-center justify-center gap-2.5 pt-1">
                    {headerAttemptId && (
                      <button
                        type="button"
                        disabled={retryingAi}
                        onClick={handleRetryAi}
                        className="min-h-[40px] px-4 py-2 rounded-xl bg-[#932120] hover:bg-[#7a1a19] disabled:opacity-60 text-white text-xs font-bold inline-flex items-center gap-1.5 cursor-pointer"
                      >
                        <RotateCcw className={`w-3.5 h-3.5 ${retryingAi ? "animate-spin" : ""}`} />
                        {retryingAi ? "Đang gửi chấm lại..." : "Thử chấm lại AI"}
                      </button>
                    )}
                    {siblings
                      .filter((s) => s.essay_id !== essayId)
                      .map((s) => (
                        <Link
                          key={s.essay_id}
                          href={`/results/${s.essay_id}`}
                          className="min-h-[40px] px-4 py-2 rounded-xl border border-zinc-200 bg-white hover:bg-zinc-50 text-zinc-800 text-xs font-bold inline-flex items-center"
                        >
                          Xem Task {s.task_no}
                        </Link>
                      ))}
                    <Link
                      href={backHref}
                      className="min-h-[40px] px-4 py-2 rounded-xl border border-zinc-200 bg-zinc-50 hover:bg-zinc-100 text-zinc-700 text-xs font-bold inline-flex items-center"
                    >
                      Trang tổng kết
                    </Link>
                  </div>
                </>
              )}
            </div>
          </div>
        )}

        {!loading && !error && result && (
          <>
            <div className="flex-1 min-h-[380px] lg:min-h-0 flex flex-col relative lg:overflow-hidden bg-white z-10">
              <div className="px-6 py-3 border-b border-zinc-100 shrink-0 bg-zinc-50/50">
                <HighlightLegend
                  activeTypes={activeTypes}
                  onTypesChange={setActiveTypes}
                />
              </div>
              <div className="flex-1 px-5 sm:px-8 py-6 overflow-y-auto no-scrollbar space-y-6">
                <WritingPromptChartCard
                  taskNo={result.task_no}
                  taskPrompt={result.task_prompt}
                  chartImageUrl={result.chart_image_url}
                  promptCategory={result.prompt_category}
                  minWords={result.min_words}
                  wordCount={result.word_count}
                  defaultOpen={true}
                />
                <div className="pt-1">
                  <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-500 mb-3">
                    Bài làm của bạn &amp; Chú thích sửa lỗi chi tiết
                  </h2>
                  <EssayHighlighter
                    content={result.content}
                    annotations={result.inline_annotations}
                    onAnnotationClick={handleAnnotationClick}
                    activeAnnotationId={activeAnnotationId}
                    activeCategoryFilter={["OVERALL", "KEYPOINTS", "SAMPLE"].includes(activeCriterion) ? null : activeCriterion as InlineAnnotation["category"]}
                    activeTypes={activeTypes}
                  />
                </div>
              </div>
            </div>

            <div className="w-full lg:w-[400px] lg:min-h-0 shrink-0 border-t lg:border-t-0 lg:border-l border-zinc-200 bg-white flex flex-col z-20">
              <ScoreSidebar
                result={result}
                activeCriterion={activeCriterion}
                setActiveCriterion={setActiveCriterion}
                activeAnnotationId={activeAnnotationId}
                setActiveAnnotationId={setActiveAnnotationId}
                activeTypes={activeTypes}
              />
            </div>
          </>
        )}
      </div>
    </div>
  );
}
