"use client";

import React, { useEffect, useState } from 'react';
import { useSearchParams, useRouter, useParams } from 'next/navigation';
import { SpeakingWorkspace } from '@/components/exam/speaking/SpeakingWorkspace';
import { ExamWorkspaceSkeleton } from '@/components/exam/shared/ExamWorkspaceSkeleton';
import { useExamWorkspaceContent } from '@/hooks/useExamWorkspaceContent';
import { discardAttempt, submitSpeakingAttempt } from '@/services/student-test-practice';
import { invalidatePracticeHistoryCache } from '@/services/practice-history-cache';
import { ExamPageNotice } from '@/components/exam/shared/ExamPageNotice';
import { MockEntryRedirectNotice } from '@/components/exam/shared/MockEntryRedirectNotice';
import { closedAttemptMessage, examLoadFailureMessage } from '@/lib/attempt-submission';
import { notifyAttemptSubmitted } from '@/stores/notification-store';
import { safeInternalPath } from '@/lib/safe-redirect';

export default function SpeakingWorkspacePage() {
  const router = useRouter();
  const routeParams = useParams();
  const testId = routeParams?.testId as string;

  const searchParams = useSearchParams();
  const requestedMode = (searchParams.get('mode') as 'exam' | 'practice') || 'practice';
  const recParam = searchParams.get('rec') || undefined;
  const parsedRank = Number.parseInt(searchParams.get('rank') ?? '', 10);
  const rankParam = Number.isNaN(parsedRank) ? undefined : parsedRank;
  const returnUrl = safeInternalPath(searchParams.get('returnUrl'), '');

  const { loading, attemptId, attemptMode, attemptError, attemptErrorStatus, contentErrorStatus, deadlineMs, speakingData, closedAttempt } =
    useExamWorkspaceContent(testId, 'speaking', requestedMode, { rec: recParam, rank: rankParam });

  // Bài Mock đã kết thúc (tự nộp khi hết giờ): tới thẳng kết quả (spec 004 US2)
  useEffect(() => {
    if (closedAttempt && closedAttempt.status !== 'abandoned') {
      router.replace(`/test-practice/speaking/${testId}/summary?attemptId=${closedAttempt.attempt_id}`);
    }
  }, [closedAttempt, router, testId]);
  const [submitError, setSubmitError] = useState<string | null>(null);

  // Attempt dở có thể khác mode trên URL; quy tắc phòng thi đi theo attempt thật trên server.
  const mode = attemptMode ? (attemptMode === 'mock' ? 'exam' : 'practice') : requestedMode;

  const handleSubmit = async () => {
    if (!attemptId) return;
    setSubmitError(null);
    const returnQuery = returnUrl ? `&returnUrl=${encodeURIComponent(returnUrl)}` : '';
    const summaryPath = `/test-practice/speaking/${testId}/summary?attemptId=${attemptId}${returnQuery}`;
    try {
      await submitSpeakingAttempt(attemptId);
      invalidatePracticeHistoryCache();
      notifyAttemptSubmitted(attemptId, speakingData?.title || 'IELTS Speaking Test', summaryPath);
      router.push(summaryPath);
    } catch (err) {
      const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
      if (detail === 'Bài thi đã được nộp trước đó') {   // nộp hai lần: lần đầu có hiệu lực (UC-08)
        invalidatePracticeHistoryCache();
        router.push(summaryPath);
        return;
      }
      setSubmitError(typeof detail === 'string' ? detail : 'Không nộp được bài. Hãy kiểm tra mạng rồi thử lại.');
    }
  };

  const handleRestartFresh = async () => {
    if (!attemptId) return;
    await discardAttempt(attemptId);
    const returnQuery = returnUrl ? `&returnUrl=${encodeURIComponent(returnUrl)}` : '';
    window.location.replace(`/test-practice/speaking/${testId}?mode=practice${returnQuery}`);
  };

  if (closedAttempt) return <ExamPageNotice message={closedAttemptMessage(closedAttempt)} />;

  const isNotFoundOrInvalidTest =
    contentErrorStatus === 404 ||
    contentErrorStatus === 400 ||
    attemptErrorStatus === 404 ||
    attemptErrorStatus === 400;

  if (isNotFoundOrInvalidTest && !speakingData && (!loading || attemptError)) {
    return (
      <ExamPageNotice
        message={examLoadFailureMessage(contentErrorStatus, attemptErrorStatus)}
        href={returnUrl || '/test-practice'}
      />
    );
  }

  if (requestedMode === 'exam' && attemptErrorStatus === 409) {
    return (
      <MockEntryRedirectNotice
        skill="speaking"
        message={attemptError || "Đề thi thử do hệ thống chọn ngẫu nhiên. Hãy bắt đầu từ mục Thi thử."}
        returnUrl={returnUrl}
      />
    );
  }

  if (attemptError || (!loading && !speakingData)) {
    return (
      <ExamPageNotice
        message={attemptError || examLoadFailureMessage(contentErrorStatus, attemptErrorStatus)}
        href={returnUrl || '/test-practice'}
        linkLabel="Quay lại"
      />
    );
  }

  if (loading || !speakingData || !attemptId) {
    return <ExamWorkspaceSkeleton skill="speaking" />;
  }

  return (
    <SpeakingWorkspace
      testData={speakingData}
      attemptId={attemptId}
      mode={mode}
      deadlineMs={deadlineMs}
      submitError={submitError}
      onAbandon={mode === 'exam' ? () => discardAttempt(attemptId) : undefined}
      onRestartFresh={mode === 'practice' ? handleRestartFresh : undefined}
      returnUrl={returnUrl || undefined}
      onSubmit={handleSubmit}
    />
  );
}
