"use client";

import React, { useState, useRef, useEffect, useMemo } from 'react';
import dynamic from 'next/dynamic';
import { useRouter } from 'next/navigation';
import { useExamCountdown } from '@/hooks/useExamCountdown';
import { ReadingTestData } from '@/types/exam';
import { ExitConfirmModal } from '@/components/exam/shared/ExitConfirmModal';
import { SubmitConfirmModal } from '@/components/exam/shared/SubmitConfirmModal';
import { GradingProgressOverlay } from '@/components/exam/shared/GradingProgressOverlay';
import { ReadingWorkspaceHeader } from '@/components/exam/reading/ReadingWorkspaceHeader';
import { ReadingPassagePane } from '@/components/exam/reading/ReadingPassagePane';
import { ReadingQuestionsPane } from '@/components/exam/reading/ReadingQuestionsPane';

const PracticeAiTutorDrawer = dynamic(
  () => import('@/components/exam/tutor/PracticeAiTutorDrawer').then((m) => m.PracticeAiTutorDrawer),
  { ssr: false, loading: () => null }
);

interface ReadingWorkspaceProps {
  testData: ReadingTestData;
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
}

export function ReadingWorkspace({ testData, mode, attemptId, attemptError, selectedParts, returnUrl, onAbandon, deadlineMs, onSubmit, initialAnswers, onAnswersChange }: ReadingWorkspaceProps) {
  const router = useRouter();
  const [activePassage, setActivePassage] = useState(0);
  const [fontSize, setFontSize] = useState<number>(17);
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
  const [flaggedQuestions, setFlaggedQuestions] = useState<Record<number, boolean>>({});
  const [highlightedEvidence, setHighlightedEvidence] = useState<{ paragraph: string; quote: string } | null>(null);
  const [focusedQuestionNo, setFocusedQuestionNo] = useState<number | null>(null);
  const [isExitModalOpen, setIsExitModalOpen] = useState<boolean>(false);
  const [isSubmitModalOpen, setIsSubmitModalOpen] = useState<boolean>(false);
  const [isGrading, setIsGrading] = useState<boolean>(false);
  const [isExpired, setIsExpired] = useState<boolean>(false);
  const passageScrollRef = useRef<HTMLDivElement>(null);

  const availablePassages = useMemo(() => {
    if (!selectedParts?.length) {
      return testData.passages.map((p, idx) => ({ ...p, passageNumber: idx + 1 }));
    }
    const partNums = selectedParts.map(Number);
    const filtered = testData.passages
      .map((p, idx) => ({ ...p, passageNumber: idx + 1 }))
      .filter((p) => partNums.includes(p.passageNumber));
    return filtered.length > 0 ? filtered : testData.passages.map((p, idx) => ({ ...p, passageNumber: idx + 1 }));
  }, [testData.passages, selectedParts]);

  const currentPassage = availablePassages[activePassage] || availablePassages[0];
  const allQuestions = useMemo(() => availablePassages.flatMap(p => p.question_groups.flatMap(g => g.questions)), [availablePassages]);

  const initialExamSeconds = Math.max(1, availablePassages.length) * 20 * 60;
  // Hết giờ thi thử: nộp bài mới nhất (server chấm bản đã lưu nếu tới muộn, BR-21)
  const timerSeconds = useExamCountdown(mode, initialExamSeconds, deadlineMs, () => {
    setIsExpired(true);
    setIsSubmitModalOpen(false);
    setIsGrading(true);
    Promise.resolve(onSubmit(userAnswers)).catch(() => {
      setIsExpired(false);
      setIsGrading(false);
    });
  });

  const handleSelectEvidence = (paragraphId: string, quote: string) => {
    setHighlightedEvidence({ paragraph: paragraphId, quote });
    if (passageScrollRef.current) {
      document.getElementById(`para-${paragraphId}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  };

  const handleToggleFlag = (qNumber: number) => {
    setFlaggedQuestions((prev) => ({ ...prev, [qNumber]: !prev[qNumber] }));
  };

  const handleQuestionPaletteClick = (qNumber: number) => {
    setFocusedQuestionNo(qNumber);
    const targetIdx = availablePassages.findIndex(p =>
      p.question_groups.some((g: any) => g.questions.some((item: any) => item.question_number === qNumber))
    );
    if (targetIdx !== -1 && targetIdx !== activePassage) {
      setActivePassage(targetIdx);
      setHighlightedEvidence(null);
    }
    setTimeout(() => {
      const el =
        document.getElementById(`reading-question-${qNumber}`) ||
        document.querySelector(`[data-question-numbers~="${qNumber}"]`);
      el?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 90);
  };

  const unansweredQuestionNumbers = useMemo(() => {
    return allQuestions
      .map(q => q.question_number)
      .filter(qNum => {
        const val = userAnswers[qNum];
        return !(typeof val === 'string' ? val.trim().length > 0 : Array.isArray(val) && val.length > 0);
      });
  }, [allQuestions, userAnswers]);

  const answeredCount = allQuestions.length - unansweredQuestionNumbers.length;

  const handleConfirmSubmit = async () => {
    setIsSubmitModalOpen(false);
    setIsGrading(true);
    try {
      await onSubmit(userAnswers);
    } catch {
      setIsGrading(false);
    }
  };

  const formatTimer = (totalSecs: number) => {
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="flex flex-col h-dvh w-full bg-zinc-50 overflow-hidden">
      <ReadingWorkspaceHeader
        title={testData.title}
        mode={mode}
        fontSize={fontSize}
        onFontSizeChange={setFontSize}
        timerSeconds={timerSeconds}
        initialExamSeconds={initialExamSeconds}
        onExitClick={() => setIsExitModalOpen(true)}
        onSubmit={() => setIsSubmitModalOpen(true)}
      />

      <div className={`flex-1 flex overflow-hidden ${isExpired ? 'pointer-events-none opacity-60 select-none' : ''}`}>
        <ReadingPassagePane
          availablePassages={availablePassages}
          activePassage={activePassage}
          fontSize={fontSize}
          highlightedEvidence={highlightedEvidence}
          userAnswers={userAnswers}
          onPassageChange={(idx) => {
            setActivePassage(idx);
            setHighlightedEvidence(null);
          }}
          passageScrollRef={passageScrollRef}
        />

        <ReadingQuestionsPane
          currentPassage={currentPassage}
          allQuestions={allQuestions}
          answeredCount={answeredCount}
          userAnswers={userAnswers}
          flaggedQuestions={flaggedQuestions}
          onAnswerChange={(qNum, val) => { setFocusedQuestionNo(qNum); setUserAnswers(prev => ({ ...prev, [qNum]: val })); }}
          onSelectEvidence={handleSelectEvidence}
          onQuestionClick={handleQuestionPaletteClick}
          onToggleFlag={handleToggleFlag}
        />

        {mode === 'practice' && (
          <PracticeAiTutorDrawer
            attemptId={attemptId}
            attemptError={attemptError}
            skill="reading"
            mode={mode}
            activeSectionNo={currentPassage?.passageNumber || activePassage + 1}
            allowedSectionNos={availablePassages.map((p) => p.passageNumber)}
            focusedQuestionNo={focusedQuestionNo}
            userAnswers={userAnswers}
            onHighlightParagraph={(para) => handleSelectEvidence(para, '')}
          />
        )}
      </div>

      <ExitConfirmModal
        isOpen={isExitModalOpen}
        mode={mode}
        onContinue={() => setIsExitModalOpen(false)}
        onExitDiscard={async () => {
          setIsExitModalOpen(false);
          if (mode === 'exam') await onAbandon?.();
          router.push(returnUrl || '/test-practice');
        }}
        onSaveDraftAndExit={() => {
          setIsExitModalOpen(false);
          router.push(returnUrl || '/test-practice');
        }}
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

      <GradingProgressOverlay
        isOpen={isGrading}
        skill="reading"
        title={testData.title}
      />
    </div>
  );
}
