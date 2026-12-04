"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ArrowLeft, Clock, RotateCcw, Play } from 'lucide-react';
import { useRouter } from 'next/navigation';
import type { MockSpeakingExamDataset, SpeakingPartData } from "@/types/exam-speaking";
import { useSpeakingRecorder, type RecordedAnswer } from '@/hooks/useSpeakingRecorder';
import { useSpeakingRoomMachine, type RoomQuestion } from '@/hooks/useSpeakingRoomMachine';
import { useSpeakingUploadQueue } from '@/hooks/useSpeakingUploadQueue';
import { getVoiceConsentAt } from '@/services/speaking-room';
import { SpeakingIntroModal } from '@/components/exam/speaking/speaking-intro-modal';
import { SpeakingConsentGate } from '@/components/exam/speaking/speaking-consent-gate';
import { SpeakingMicCheck } from '@/components/exam/speaking/speaking-mic-check';
import {
  PART_GUIDE_DISMISSED_KEY,
  SpeakingPartGuideline,
  isPartGuideDismissed,
} from '@/components/exam/speaking/speaking-part-guideline';
import { SpeakingQuestionSidebar } from '@/components/exam/speaking/speaking-question-sidebar';
import { SpeakingVirtualRoomStage } from '@/components/exam/speaking/speaking-virtual-room-stage';
import { SpeakingAidsPanel } from '@/components/exam/speaking/speaking-aids-panel';
import { SpeakingReviewScreen } from '@/components/exam/speaking/speaking-review-screen';
import { ExitConfirmModal } from '@/components/exam/shared/ExitConfirmModal';
import { useSuppressSiteGuide } from '@/stores/site-guide-store';

type ViewPhase = 'intro' | 'consent' | 'mic_check' | 'resume_choice' | 'guideline' | 'testing' | 'review';
type PartNumber = 1 | 2 | 3;

interface SpeakingWorkspaceProps {
  testData: MockSpeakingExamDataset;
  attemptId: string;
  mode?: 'exam' | 'practice';
  deadlineMs?: number | null;
  returnUrl?: string;
  submitError?: string | null;
  /** Thi thử (exam): gọi khi Learner thoát giữa chừng để backend ghi nhận abandoned. */
  onAbandon?: () => Promise<unknown> | void;
  /** Luyện tập (practice): xoá attempt dở để bắt đầu lượt mới từ Câu 1. */
  onRestartFresh?: () => Promise<unknown> | void;
  onSubmit: () => Promise<void>;
}

const INTRO_DISMISSED_KEY = 'moonlab_speaking_intro_dismissed';

function introDismissed(): boolean {
  try {
    return localStorage.getItem(INTRO_DISMISSED_KEY) === 'true';
  } catch {
    return false;
  }
}

export function SpeakingWorkspace({
  testData: exam, attemptId, mode = 'exam', deadlineMs, returnUrl, submitError, onAbandon, onRestartFresh, onSubmit,
}: SpeakingWorkspaceProps) {
  useSuppressSiteGuide("exam-workspace");
  const router = useRouter();
  const isMock = mode === 'exam';
  const parts = exam.parts;

  const [viewPhase, setViewPhase] = useState<ViewPhase>('intro');
  const [currentPart, setCurrentPart] = useState<PartNumber>(parts[0]?.part_number ?? 1);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [notesByQuestion, setNotesByQuestion] = useState<Record<string, string>>({});
  const [isExitModalOpen, setIsExitModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [micLost, setMicLost] = useState(false);
  const [waitingAnswers, setWaitingAnswers] = useState(false);
  const [restartingFresh, setRestartingFresh] = useState(false);
  const [remainingMs, setRemainingMs] = useState<number | null>(null);
  const submittedRef = useRef(false);
  const seenPartsRef = useRef<Set<PartNumber>>(new Set());

  const recorder = useSpeakingRecorder(() => setMicLost(true));
  const uploads = useSpeakingUploadQueue(attemptId);
  const { answers } = uploads;

  const activePartData = parts.find((p: SpeakingPartData) => p.part_number === currentPart) ?? parts[0];
  const questions = useMemo(() => activePartData?.questions ?? [], [activePartData]);
  const currentQuestion = questions[currentQuestionIndex];

  const allQuestions = useMemo(
    () => parts.flatMap((part) => (part.questions ?? []).map((question, index) => ({ part: part.part_number, index, question }))),
    [parts],
  );

  const enterPart = useCallback((partNum: PartNumber, qIndex: number) => {
    setCurrentPart(partNum);
    setCurrentQuestionIndex(qIndex);
    if (isPartGuideDismissed() || seenPartsRef.current.has(partNum)) {
      setViewPhase('testing');
    } else {
      seenPartsRef.current.add(partNum);
      setViewPhase('guideline');
    }
  }, []);

  /** Câu đầu tiên chưa có câu trả lời, để làm tiếp sau khi tải lại trang. */
  const goToFirstUnanswered = useCallback(() => {
    const next = allQuestions.find(({ question }) => !answers[question.id]);
    if (!next) return setViewPhase('review');
    enterPart(next.part, next.index);
  }, [allQuestions, answers, enterPart]);

  const handleNextQuestion = useCallback(() => {
    if (currentQuestionIndex + 1 < questions.length) {
      setCurrentQuestionIndex((index) => index + 1);
      return;
    }
    const nextPart = parts.find((part) => part.part_number > currentPart);
    if (nextPart) {
      enterPart(nextPart.part_number, 0);
    } else {
      setViewPhase('review');
    }
  }, [currentPart, currentQuestionIndex, enterPart, parts, questions.length]);

  const roomQuestion = useMemo<RoomQuestion | undefined>(() => {
    if (!currentQuestion) return undefined;
    return {
      key: currentQuestion.id,
      audioUrl: currentQuestion.audio_prompt_url,
      prepSeconds: currentQuestion.prep_time_sec ?? 0,
      answerSeconds: currentQuestion.answer_time_sec ?? 45,
      answered: !!answers[currentQuestion.id],
    };
  }, [answers, currentQuestion]);

  const { enqueue } = uploads;
  const handleRecorded = useCallback(
    (questionKey: string, answer: RecordedAnswer) => enqueue(questionKey, answer),
    [enqueue],
  );

  const room = useSpeakingRoomMachine({
    active: viewPhase === 'testing',
    question: roomQuestion,
    isMock,
    startRecording: recorder.start,
    stopRecording: recorder.stop,
    discardRecording: recorder.discard,
    onRecorded: handleRecorded,
    onAdvance: handleNextQuestion,
    onRecordingFailed: () => setMicLost(true),
  });

  const { waitForAll } = uploads;
  const finishTest = useCallback(async () => {
    if (submittedRef.current) return;
    submittedRef.current = true;
    setSubmitting(true);
    await waitForAll();
    try {
      await onSubmit();
    } finally {
      submittedRef.current = false;
      setSubmitting(false);
    }
  }, [onSubmit, waitForAll]);

  // Đồng hồ thi thử: server giữ deadline (BR-07), hết giờ thì giữ phần đã nói và tự nộp (FR-12)
  const { stopForDeadline } = room;
  useEffect(() => {
    if (!isMock || !deadlineMs) return;
    const timer = setInterval(() => {
      const left = deadlineMs - Date.now();
      setRemainingMs(Math.max(0, left));
      if (left <= 0) {
        clearInterval(timer);
        setViewPhase('review');
        void stopForDeadline().then(finishTest);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [deadlineMs, finishTest, isMock, stopForDeadline]);

  const { requestMic } = recorder;
  const handleIntroDone = useCallback(() => {
    return getVoiceConsentAt()
      .catch(() => null)
      .then((consentAt) => setViewPhase(consentAt ? 'mic_check' : 'consent'));
  }, []);

  useEffect(() => {
    if (introDismissed()) void handleIntroDone();
  }, [handleIntroDone]);

  const proceedAfterMic = useCallback(() => {
    if (isMock) {
      goToFirstUnanswered();
      return;
    }
    const hasSavedAnswers = allQuestions.some(({ question }) => !!answers[question.id]);
    if (hasSavedAnswers) {
      setViewPhase('resume_choice');
    } else {
      enterPart(parts[0]?.part_number ?? 1, 0);
    }
  }, [allQuestions, answers, enterPart, goToFirstUnanswered, isMock, parts]);

  const handleMicPassed = () => {
    void requestMic();
    if (!isMock && !uploads.loaded) {
      setWaitingAnswers(true);
      return;
    }
    proceedAfterMic();
  };

  useEffect(() => {
    if (!waitingAnswers || !uploads.loaded) return;
    const t = window.setTimeout(() => {
      setWaitingAnswers(false);
      proceedAfterMic();
    }, 0);
    return () => window.clearTimeout(t);
  }, [waitingAnswers, uploads.loaded, proceedAfterMic]);

  const handleRestartFreshClick = async () => {
    if (restartingFresh) return;
    if (!onRestartFresh) {
      enterPart(parts[0]?.part_number ?? 1, 0);
      return;
    }
    try {
      setRestartingFresh(true);
      await onRestartFresh();
    } finally {
      setRestartingFresh(false);
    }
  };

  const handleSelectQuestion = (partNumber: PartNumber, index: number) => {
    if (isMock) return;
    if (partNumber !== currentPart) {
      enterPart(partNumber, index);
    } else {
      setCurrentQuestionIndex(index);
      setViewPhase('testing');
    }
  };

  const openQuestion = (partNumber: PartNumber, index: number) => {
    setCurrentPart(partNumber);
    setCurrentQuestionIndex(index);
    setViewPhase('testing');
  };

  const handleExit = () => setIsExitModalOpen(true);

  const recordedStatus = useMemo(() => {
    const map: Record<string, boolean> = {};
    for (const { part, index, question } of allQuestions) map[`p${part}_q${index + 1}`] = !!answers[question.id];
    return map;
  }, [allQuestions, answers]);

  const clock = remainingMs === null ? null : (
    <span className="flex items-center gap-1.5 text-xs font-bold font-mono text-rose-300">
      <Clock className="w-3.5 h-3.5" />
      {Math.floor(remainingMs / 60000).toString().padStart(2, '0')}:{Math.floor((remainingMs % 60000) / 1000).toString().padStart(2, '0')}
    </span>
  );

  const answeredCount = useMemo(
    () => allQuestions.filter(({ question }) => !!answers[question.id]).length,
    [allQuestions, answers],
  );

  const currentNotes = currentQuestion ? (notesByQuestion[currentQuestion.id] ?? '') : '';
  const handleNotesChange = (val: string) => {
    if (!currentQuestion) return;
    setNotesByQuestion((prev) => ({ ...prev, [currentQuestion.id]: val }));
  };

  return (
    <div className="h-dvh w-full overflow-y-auto no-scrollbar bg-slate-950 text-slate-100 flex flex-col justify-between">
      <SpeakingIntroModal
        isOpen={viewPhase === 'intro' && !introDismissed()}
        onClose={handleExit}
        onConfirm={handleIntroDone}
      />

      {viewPhase === 'consent' && (
        <SpeakingConsentGate onAccepted={() => setViewPhase('mic_check')} onDecline={handleExit} />
      )}

      {viewPhase === 'mic_check' && !waitingAnswers && (
        <SpeakingMicCheck
          micError={recorder.micError}
          requestMic={recorder.requestMic}
          getLevel={recorder.getLevel}
          startRecording={recorder.start}
          stopRecording={recorder.stop}
          allowSkip={!isMock}
          onSkip={handleMicPassed}
          onPassed={handleMicPassed}
        />
      )}

      {waitingAnswers && (
        <div className="flex-1 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl px-6 py-5 text-sm font-semibold text-slate-200 shadow-xl">
            Đang kiểm tra dữ liệu bài luyện trước đó...
          </div>
        </div>
      )}

      {viewPhase === 'resume_choice' && (
        <div className="flex-1 flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-slate-900 text-slate-100 border border-slate-700 rounded-3xl shadow-2xl p-6 space-y-5">
            <div className="space-y-1.5 text-center">
              <span className="inline-flex px-3 py-1 rounded-full text-[11px] font-bold bg-amber-500/15 text-amber-300 border border-amber-400/30">
                Bài luyện tập trước đó đang dở
              </span>
              <h2 className="text-lg font-bold text-white pt-1">
                Bạn muốn làm tiếp hay bắt đầu lại?
              </h2>
              <p className="text-sm text-slate-300 leading-relaxed">
                Hệ thống tìm thấy <strong className="text-white">{answeredCount}/{allQuestions.length} câu</strong> đã ghi âm từ lượt luyện tập trước của đề này.
              </p>
            </div>
            <div className="space-y-2.5">
              <button
                type="button"
                disabled={restartingFresh}
                onClick={() => void handleRestartFreshClick()}
                className="w-full py-3 px-4 bg-[#932120] hover:bg-[#7a1a19] disabled:opacity-60 text-white font-bold rounded-2xl text-sm flex items-center justify-center gap-2 cursor-pointer transition-colors"
              >
                <RotateCcw className={`w-4 h-4 ${restartingFresh ? 'animate-spin' : ''}`} />
                {restartingFresh ? 'Đang tạo lượt mới...' : 'Làm mới từ Part 1 · Câu 1'}
              </button>
              <button
                type="button"
                disabled={restartingFresh}
                onClick={goToFirstUnanswered}
                className="w-full py-3 px-4 bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-100 font-semibold rounded-2xl text-sm flex items-center justify-center gap-2 cursor-pointer transition-colors"
              >
                <Play className="w-4 h-4 text-emerald-400" />
                Tiếp tục từ câu chưa làm
              </button>
            </div>
          </div>
        </div>
      )}

      {viewPhase === 'guideline' && activePartData && (
        <SpeakingPartGuideline
          partNumber={currentPart}
          instructions={activePartData.instructions}
          guidelines={activePartData.guidelines}
          onBack={handleExit}
          onStart={(dismiss) => {
            if (dismiss) {
              try {
                localStorage.setItem(PART_GUIDE_DISMISSED_KEY, 'true');
              } catch {}
            }
            setViewPhase('testing');
          }}
        />
      )}

      {viewPhase === 'review' && (
        <SpeakingReviewScreen
          testTitle={exam.title}
          parts={parts}
          answers={answers}
          isMock={isMock}
          submitting={submitting}
          submitError={submitError ?? null}
          onBackToExam={() => setViewPhase('testing')}
          onRetakeQuestion={openQuestion}
          onRetryUpload={uploads.retry}
          onSubmitForAnalysis={() => void finishTest()}
        />
      )}

      {viewPhase === 'testing' && activePartData && (
        <div className="flex-1 flex flex-col justify-between">
          <header className="w-full bg-slate-900/95 backdrop-blur-xs border-b border-slate-800 px-4 py-3 flex items-center justify-between gap-3 sticky top-0 z-30 shadow-xs">
            <div className="flex items-center gap-2.5 min-w-0">
              <button
                type="button"
                onClick={handleExit}
                className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 transition-colors cursor-pointer shrink-0"
                title="Rời khỏi phòng thi"
                aria-label="Rời khỏi phòng thi"
              >
                <ArrowLeft className="w-4 h-4" />
              </button>
              <span
                className={`hidden sm:inline-flex px-2.5 py-1 rounded-full text-[11px] font-bold border shrink-0 ${
                  isMock
                    ? 'bg-[#932120]/30 text-rose-200 border-[#932120]/50'
                    : 'bg-slate-800 text-slate-200 border-slate-700'
                }`}
              >
                {isMock ? 'Thi thử IELTS' : 'Luyện tập'}
              </span>
            </div>
            <h1 className="text-xs sm:text-sm font-bold text-white text-center max-w-2xl truncate px-2">
              {exam.title}
            </h1>
            <div className="flex items-center gap-2.5 shrink-0">
              <span className="hidden md:inline-flex items-center px-2.5 py-1 rounded-full bg-slate-800 text-slate-200 text-[11px] font-bold tabular-nums border border-slate-700">
                Đã trả lời {answeredCount}/{allQuestions.length}
              </span>
              {clock}
            </div>
          </header>

          <main className="flex-1 max-w-7xl w-full mx-auto p-3 sm:p-5 flex flex-col lg:flex-row gap-4 items-stretch">
            <SpeakingQuestionSidebar
              parts={parts}
              currentPart={currentPart}
              currentQuestionIndex={currentQuestionIndex}
              recordedStatus={recordedStatus}
              locked={isMock || room.phase === 'recording'}
              onSelectQuestion={handleSelectQuestion}
              onOpenReview={() => setViewPhase('review')}
            />

            <SpeakingVirtualRoomStage
              partNumber={currentPart}
              questionIndex={currentQuestionIndex}
              totalQuestions={questions.length}
              questionItem={currentQuestion}
              cueCard={activePartData.cue_card}
              phase={room.phase}
              secondsLeft={room.secondsLeft}
              isMock={isMock}
              answer={currentQuestion ? answers[currentQuestion.id] : undefined}
              getLevel={recorder.getLevel}
              onReplayPrompt={room.replayPrompt}
              onStop={() => void room.stopManually()}
              onSkipPreparation={room.skipPreparation}
              onRerecord={room.rerecord}
              onRetryUpload={() => currentQuestion && uploads.retry(currentQuestion.id)}
              onNextQuestion={handleNextQuestion}
            />

            {!isMock && (
              <SpeakingAidsPanel
                ideas={currentQuestion?.ideas || activePartData.cue_card?.ideas}
                notes={currentNotes}
                onNotesChange={handleNotesChange}
              />
            )}
          </main>
        </div>
      )}

      {micLost && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="w-full max-w-md bg-slate-900 text-slate-100 border border-slate-700 rounded-3xl shadow-2xl p-6 space-y-3 text-center">
            <h2 className="text-lg font-bold text-white">Mất kết nối micro</h2>
            <p className="text-sm text-slate-300">Các câu đã ghi vẫn được giữ. Bạn có thể nộp phần đã làm, hoặc kết nối lại micro rồi tải lại trang để làm tiếp.</p>
            <button
              onClick={() => { setMicLost(false); setViewPhase('review'); }}
              className="w-full py-3 px-4 bg-[#932120] hover:bg-[#7a1a19] text-white font-semibold rounded-2xl text-sm cursor-pointer"
            >
              Xem lại bài đã làm
            </button>
          </div>
        </div>
      )}

      <ExitConfirmModal
        isOpen={isExitModalOpen}
        mode={mode}
        onContinue={() => setIsExitModalOpen(false)}
        onExitDiscard={async () => { if (mode === 'exam') await onAbandon?.(); router.push(returnUrl || '/test-practice'); }}
      />
    </div>
  );
}
