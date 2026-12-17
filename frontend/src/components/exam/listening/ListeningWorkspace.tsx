"use client";

import React, { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import dynamic from 'next/dynamic';
import { useRouter } from 'next/navigation';
import { useExamCountdown } from '@/hooks/useExamCountdown';
import { useExamFlags } from '@/hooks/useExamFlags';
import { ListeningTestData } from "@/types/exam-listening";
import { ExitConfirmModal } from '@/components/exam/shared/ExitConfirmModal';
import { SubmitConfirmModal } from '@/components/exam/shared/SubmitConfirmModal';
import { GradingProgressOverlay } from '@/components/exam/shared/GradingProgressOverlay';
import { ListeningWorkspaceHeader } from '@/components/exam/listening/ListeningWorkspaceHeader';
import { ListeningAudioBar } from '@/components/exam/listening/ListeningAudioBar';
import { ListeningQuestionsPane } from '@/components/exam/listening/ListeningQuestionsPane';
import { AnnotationToolbarPopover } from '@/components/exam/annotations/AnnotationToolbarPopover';
import { ExamNotesDrawer } from '@/components/exam/annotations/ExamNotesDrawer';
import { useListeningPlayer } from '@/hooks/useListeningPlayer';
import { useExamAnnotationsStore } from '@/stores/exam-annotations-store';
import { recordMockAudioPlay } from '@/services/student-test-practice';
import { useSuppressSiteGuide } from '@/stores/site-guide-store';

const PracticeAiTutorDrawer = dynamic(
  () => import('@/components/exam/tutor/PracticeAiTutorDrawer').then((m) => m.PracticeAiTutorDrawer),
  { ssr: false, loading: () => null }
);

const sectionAudioKey = (s: { section_id?: string; section_number: number }) => s.section_id || String(s.section_number);

interface ListeningWorkspaceProps {
  testData: ListeningTestData;
  mode: 'exam' | 'practice';
  attemptId?: string | null;
  attemptError?: string | null;
  selectedParts?: string[];
  returnUrl?: string;
  /** Thi thử (exam): gọi khi Learner thoát giữa chừng để backend ghi nhận abandoned. */
  onAbandon?: () => Promise<unknown> | void;
  /** Hạn nộp của thi thử theo đồng hồ client (ms); null nếu không có. */
  deadlineMs?: number | null;
  onSubmit: (userAnswers: Record<number, string | string[]>) => Promise<void> | void;
  /** Bài đã lưu trên server khi làm tiếp (FR-11): số câu -> câu trả lời. */
  initialAnswers?: Record<string, string | string[]>;
  /** Báo mỗi lần đáp án đổi để trang cha tự lưu lên server. */
  onAnswersChange?: (answers: Record<number, string | string[]>) => void;
  /** Thi thử: section_id -> lúc audio bắt đầu phát (ms), để mở lại thì nghe tiếp chứ không nghe lại. */
  audioStartedAtMs?: Record<string, number>;
}

export function ListeningWorkspace({ testData, mode, attemptId, attemptError, selectedParts, returnUrl, onAbandon, deadlineMs, onSubmit, initialAnswers, onAnswersChange, audioStartedAtMs }: ListeningWorkspaceProps) {
  useSuppressSiteGuide("exam-workspace");
  const router = useRouter();
  const availableSections = useMemo(() => {
    const list = testData.sections.map((s, idx) => ({ ...s, sectionNumber: s.section_number || idx + 1 }));
    if (!selectedParts?.length) return list;
    const partNums = selectedParts.map(Number);
    const filtered = list.filter((s) => partNums.includes(s.sectionNumber));
    return filtered.length > 0 ? filtered : list;
  }, [testData.sections, selectedParts]);

  // Thi thử mở lại giữa chừng: tiếp tục ở section đã phát gần nhất, không quay về Section 1 (BR-07)
  const [resumedSection] = useState<number>(() =>
    mode === 'exam'
      ? availableSections.reduce((last, s, idx) => (audioStartedAtMs?.[sectionAudioKey(s)] !== undefined ? idx : last), -1)
      : -1
  );
  const [activeSection, setActiveSection] = useState<number>(Math.max(0, resumedSection));
  const [activeAudioSection, setActiveAudioSection] = useState<number>(Math.max(0, resumedSection));
  const [examPhase, setExamPhase] = useState<'audio' | 'review' | 'expired'>('audio');
  const [reviewSeconds, setReviewSeconds] = useState<number>(120);
  const [userAnswers, setUserAnswers] = useState<Record<number, string | string[]>>({});

  // Khôi phục bài đã lưu trên server khi nó tới; câu Learner vừa trả lời trước đó thì giữ bản mới
  // Mốc ban đầu là undefined: bài đã lưu có sẵn ngay lúc mở (Mock tải đề sau khi có attempt) cũng được khôi phục
  const [restoredFrom, setRestoredFrom] = useState<typeof initialAnswers>(undefined);
  if (initialAnswers !== restoredFrom) {
    setRestoredFrom(initialAnswers);
    const restored: Record<number, string | string[]> = {};
    Object.entries(initialAnswers || {}).forEach(([num, value]) => { restored[Number(num)] = value; });
    setUserAnswers(prev => ({ ...restored, ...prev }));
  }
  useEffect(() => { onAnswersChange?.(userAnswers); }, [userAnswers, onAnswersChange]);
  const { flaggedQuestions, toggleFlag: handleToggleFlag, clearFlags } = useExamFlags(
    'listening',
    testData.test_id,
    attemptId
  );
  const initAnnotations = useExamAnnotationsStore((s) => s.initSession);
  const notesCount = useExamAnnotationsStore((s) => s.orderedIds.length);
  useEffect(() => {
    initAnnotations(`listening:${attemptId || testData.test_id}`);
  }, [initAnnotations, attemptId, testData.test_id]);

  const [focusedQuestionNo, setFocusedQuestionNo] = useState<number | null>(null);
  const [isNotesOpen, setIsNotesOpen] = useState<boolean>(false);
  const [isTutorOpen, setIsTutorOpen] = useState<boolean>(false);
  const [isExitModalOpen, setIsExitModalOpen] = useState<boolean>(false);
  const [isSubmitModalOpen, setIsSubmitModalOpen] = useState<boolean>(false);
  const [isGrading, setIsGrading] = useState<boolean>(false);
  const hlRootRef = useRef<HTMLDivElement>(null);

  const currentSection = availableSections[activeSection] || availableSections[0];
  const audioSection =
    mode === 'exam'
      ? availableSections[activeAudioSection] || availableSections[0]
      : currentSection;
  const allQuestions = useMemo(() => availableSections.flatMap(s => s.question_groups.flatMap(g => g.questions)), [availableSections]);

  const handleAudioEnded = () => {
    if (mode !== 'exam') return;
    if (activeAudioSection < availableSections.length - 1) {
      setActiveAudioSection((prev) => prev + 1);
    } else {
      setExamPhase('review');
      setReviewSeconds(120);
    }
  };

  const player = useListeningPlayer({
    audioUrl: audioSection?.audio_url,
    sectionKey: audioSection ? sectionAudioKey(audioSection) : undefined,
    defaultDuration: audioSection?.duration_seconds || 450,
    autoPlayOnSectionChange: mode === 'exam',
    onEnded: handleAudioEnded,
    livePlayback:
      mode === 'exam'
        ? {
            startedAtMs: audioStartedAtMs ?? {},
            onFirstPlay: (sectionId) => { if (attemptId) void recordMockAudioPlay(attemptId, sectionId); },
          }
        : undefined,
  });

  // Thi thử: trình duyệt hỏi lại trước khi tải lại hoặc đóng tab, vì audio vẫn chạy tiếp
  const warnBeforeLeaving = mode === 'exam' && !isGrading;
  useEffect(() => {
    if (!warnBeforeLeaving) return;
    const onBeforeUnload = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener('beforeunload', onBeforeUnload);
    return () => window.removeEventListener('beforeunload', onBeforeUnload);
  }, [warnBeforeLeaving]);

  // BR-07: Listening Mock 30 phút cho cả 4 section (7,5 phút/section). Phải khớp deadline server
  // (tests.duration_minutes = 30), nếu dài hơn thì bài tự nộp lúc hết giờ bị server từ chối 409.
  const initialExamSeconds = Math.round((Math.max(1, availableSections.length) * 30 * 60) / 4);
  const latestAnswersRef = useRef(userAnswers);
  const latestOnSubmitRef = useRef(onSubmit);
  const autoSubmittedRef = useRef(false);

  useEffect(() => {
    latestAnswersRef.current = userAnswers;
  }, [userAnswers]);

  useEffect(() => {
    latestOnSubmitRef.current = onSubmit;
  }, [onSubmit]);

  const triggerAutoSubmit = useCallback(() => {
    if (autoSubmittedRef.current) return;
    autoSubmittedRef.current = true;
    setExamPhase('expired');
    setIsSubmitModalOpen(false);
    setIsGrading(true);
    Promise.resolve(latestOnSubmitRef.current(latestAnswersRef.current)).catch(() => {
      autoSubmittedRef.current = false;
      setIsGrading(false);
    });
  }, []);

  // Hết giờ thi thử: nộp bài mới nhất (server chấm bản đã lưu nếu tới muộn, BR-21)
  const timerSeconds = useExamCountdown(mode, initialExamSeconds, deadlineMs, triggerAutoSubmit);

  useEffect(() => {
    if (mode !== 'exam' || examPhase !== 'review') return;
    const id = setInterval(() => {
      setReviewSeconds((prev) => {
        if (prev <= 1) {
          clearInterval(id);
          triggerAutoSubmit();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [mode, examPhase, triggerAutoSubmit]);

  const handleQuestionPaletteClick = useCallback(
    (qNumber: number) => {
      setFocusedQuestionNo(qNumber);
      const targetIdx = availableSections.findIndex((s) =>
        s.question_groups.some((g) => g.questions.some((item: { question_number: number }) => item.question_number === qNumber))
      );
      if (targetIdx !== -1 && targetIdx !== activeSection) {
        setActiveSection(targetIdx);
      }
      setTimeout(() => {
        const el =
          document.getElementById(`reading-question-${qNumber}`) ||
          document.querySelector(`[data-question-numbers~="${qNumber}"]`);
        el?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }, 90);
    },
    [availableSections, activeSection]
  );

  const handleSectionChange = useCallback((idx: number) => {
    setActiveSection(idx);
  }, []);

  const handleAnswerChange = useCallback((qNum: number, val: string | string[]) => {
    setFocusedQuestionNo(qNum);
    setUserAnswers((prev) => ({ ...prev, [qNum]: val }));
  }, []);

  const handleToggleNotes = useCallback(() => {
    setIsNotesOpen((prev) => {
      const next = !prev;
      if (next) setIsTutorOpen(false);
      return next;
    });
  }, []);

  const handleTutorOpenChange = useCallback((nextOpen: boolean) => {
    setIsTutorOpen(nextOpen);
    if (nextOpen) setIsNotesOpen(false);
  }, []);

  const handleJumpToScope = useCallback(
    (scopeId: string) => {
      const parts = scopeId.split(':');
      const prefix = parts[0];
      const key = parts[1];
      let targetIdx = -1;

      if (prefix === 'q' && key) {
        const qNum = Number(key);
        targetIdx = availableSections.findIndex((s) =>
          s.question_groups.some((g) => g.questions.some((item: { question_number: number }) => item.question_number === qNum))
        );
      } else if ((prefix === 'g' || prefix === 't' || prefix === 'tbl') && key) {
        targetIdx = availableSections.findIndex((s) =>
          s.question_groups.some((g) => g.group_id === key)
        );
      }

      if (targetIdx !== -1 && targetIdx !== activeSection) {
        setActiveSection(targetIdx);
      }

      setTimeout(() => {
        const root = hlRootRef.current;
        if (!root) return;
        const target = Array.from(root.querySelectorAll<HTMLElement>('[data-hl-scope]')).find(
          (el) => el.getAttribute('data-hl-scope') === scopeId
        );
        target?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }, 110);
    },
    [availableSections, activeSection]
  );

  const unansweredQuestionNumbers = useMemo(() => {
    return allQuestions.map(q => q.question_number).filter(qNum => {
      const val = userAnswers[qNum];
      return !(typeof val === 'string'
        ? val.trim().length > 0
        : Array.isArray(val) && val.some((v) => String(v ?? '').trim().length > 0));
    });
  }, [allQuestions, userAnswers]);

  const answeredCount = allQuestions.length - unansweredQuestionNumbers.length;

  const handleConfirmSubmit = async () => {
    setIsSubmitModalOpen(false);
    setIsGrading(true);
    try {
      await onSubmit(userAnswers);
      clearFlags();
    } catch {
      setIsGrading(false);
    }
  };

  const formatTimer = (s: number) => `${Math.floor(s / 60).toString().padStart(2, '0')}:${(s % 60).toString().padStart(2, '0')}`;

  // Bài đã tự lưu lên server (FR-11): thoát rồi quay lại vẫn làm tiếp được
  const handleSaveDraft = () => {
    setIsExitModalOpen(false);
    router.push(returnUrl || '/test-practice');
  };

  return (
    <div className="flex flex-col h-dvh w-full bg-zinc-50 overflow-hidden relative">
      <ListeningWorkspaceHeader
        title={testData.title}
        mode={mode}
        timerSeconds={timerSeconds}
        initialExamSeconds={initialExamSeconds}
        examPhase={examPhase}
        reviewSeconds={reviewSeconds}
        activeAudioSectionNumber={audioSection?.sectionNumber || activeAudioSection + 1}
        totalSections={availableSections.length}
        notesCount={notesCount}
        isNotesOpen={isNotesOpen}
        onToggleNotes={handleToggleNotes}
        onExitClick={() => setIsExitModalOpen(true)}
        onSubmit={() => setIsSubmitModalOpen(true)}
      />

      <ListeningAudioBar
        audioRef={player.audioRef}
        audioUrl={audioSection?.audio_url}
        isPlaying={player.isPlaying}
        isBuffering={player.isBuffering}
        audioError={player.audioError}
        onTogglePlay={player.togglePlay}
        currentTime={player.currentTime}
        durationSeconds={player.duration}
        onRewind5s={() => player.rewind(5)}
        onForward5s={() => player.forward(5)}
        playbackSpeed={player.playbackSpeed}
        onSpeedChange={player.changeSpeed}
        isMuted={player.isMuted}
        onToggleMute={player.toggleMute}
        mode={mode}
        activeAudioSectionNumber={audioSection?.sectionNumber || activeAudioSection + 1}
        totalSections={availableSections.length}
        examPhase={examPhase}
        volume={player.volume}
        onVolumeChange={player.changeVolume}
        onSeek={player.seek}
        audioEventHandlers={player.audioEventHandlers}
      />

      {resumedSection >= 0 && examPhase === 'audio' && !player.isPlaying && (
        <div role="status" className="bg-amber-50 border-b border-amber-200 px-6 py-2.5 shrink-0 text-xs sm:text-sm text-amber-900 font-medium">
          Audio thi thử chỉ phát một lần và vẫn chạy khi bạn rời phòng thi. Bấm nút phát để nghe tiếp từ vị trí hiện tại.
        </div>
      )}

      {mode === 'exam' && examPhase === 'review' && (
        <div
          role="status"
          className="bg-amber-50 border-b border-amber-200 px-6 py-2.5 flex items-center justify-between gap-4 shrink-0 text-xs sm:text-sm text-amber-900 font-medium"
        >
          <span>
            Audio đã kết thúc. Bạn có <strong className="font-bold text-amber-950">{formatTimer(reviewSeconds)}</strong> để kiểm tra lại toàn bộ đáp án trước khi hệ thống tự động nộp bài.
          </span>
          <button
            type="button"
            onClick={handleConfirmSubmit}
            className="px-3 py-1 rounded-lg bg-[#932120] text-white text-xs font-bold hover:bg-[#7a1a19] shrink-0 cursor-pointer"
          >
            Nộp bài ngay
          </button>
        </div>
      )}

      <div ref={hlRootRef} data-hl-root="true" className="flex-1 flex overflow-hidden relative">
        <ListeningQuestionsPane
          availableSections={availableSections}
          activeSection={activeSection}
          playingAudioSection={mode === 'exam' ? activeAudioSection : undefined}
          isExamAudioPlaying={mode === 'exam' && player.isPlaying}
          currentSection={currentSection}
          allQuestions={allQuestions}
          answeredCount={answeredCount}
          userAnswers={userAnswers}
          flaggedQuestions={flaggedQuestions}
          isLocked={mode === 'exam' && examPhase === 'expired'}
          onSectionChange={handleSectionChange}
          onAnswerChange={handleAnswerChange}
          onQuestionClick={handleQuestionPaletteClick}
          onToggleFlag={handleToggleFlag}
        />

        {mode === 'practice' && (
          <PracticeAiTutorDrawer
            attemptId={attemptId}
            attemptError={attemptError}
            skill="listening"
            mode={mode}
            activeSectionNo={currentSection?.sectionNumber || activeSection + 1}
            allowedSectionNos={availableSections.map((s) => s.sectionNumber)}
            focusedQuestionNo={focusedQuestionNo}
            userAnswers={userAnswers}
            externalOpen={isTutorOpen}
            onOpenChange={handleTutorOpenChange}
          />
        )}
      </div>

      <AnnotationToolbarPopover rootRef={hlRootRef} />
      <ExamNotesDrawer
        isOpen={isNotesOpen}
        onClose={() => setIsNotesOpen(false)}
        onJumpToScope={handleJumpToScope}
      />

      <ExitConfirmModal
        isOpen={isExitModalOpen}
        mode={mode}
        onContinue={() => setIsExitModalOpen(false)}
        onExitDiscard={async () => {
          setIsExitModalOpen(false);
          if (mode === 'exam') await onAbandon?.();
          router.push(returnUrl || '/test-practice');
        }}
        onSaveDraftAndExit={handleSaveDraft}
      />

      <SubmitConfirmModal
        isOpen={isSubmitModalOpen}
        onClose={() => setIsSubmitModalOpen(false)}
        onConfirm={handleConfirmSubmit}
        totalQuestions={allQuestions.length}
        answeredCount={answeredCount}
        unansweredQuestionNumbers={unansweredQuestionNumbers}
        timerFormatted={formatTimer(timerSeconds)}
        onJumpToQuestion={handleQuestionPaletteClick}
      />

      <GradingProgressOverlay isOpen={isGrading} skill="listening" title={testData.title} />
    </div>
  );
}
