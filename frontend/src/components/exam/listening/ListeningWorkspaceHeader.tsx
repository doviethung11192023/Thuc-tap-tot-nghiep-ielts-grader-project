"use client";

import React from 'react';
import { ArrowLeft, Send, StickyNote } from 'lucide-react';
import { ExamTabularTimer } from '@/components/exam/shared/ExamTabularTimer';

interface ListeningWorkspaceHeaderProps {
  title: string;
  mode: 'exam' | 'practice';
  timerSeconds: number;
  initialExamSeconds: number;
  examPhase?: 'audio' | 'review' | 'expired';
  reviewSeconds?: number;
  activeAudioSectionNumber?: number;
  totalSections?: number;
  notesCount?: number;
  isNotesOpen?: boolean;
  onToggleNotes?: () => void;
  onExitClick: () => void;
  onSubmit: () => void;
}

export function ListeningWorkspaceHeader({
  title,
  mode,
  timerSeconds,
  initialExamSeconds,
  examPhase = 'audio',
  reviewSeconds = 120,
  activeAudioSectionNumber = 1,
  totalSections = 4,
  notesCount = 0,
  isNotesOpen = false,
  onToggleNotes,
  onExitClick,
  onSubmit,
}: ListeningWorkspaceHeaderProps) {
  const formatDisplayTime = (totalSecs: number) => {
    const mins = Math.floor(totalSecs / 60);
    const secs = totalSecs % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="bg-white border-b border-zinc-200 px-5 py-2.5 h-14 flex items-center justify-between shadow-xs shrink-0 z-20">
      <div className="flex items-center gap-3">
        <button 
          onClick={onExitClick}
          className="w-9 h-9 flex items-center justify-center hover:bg-zinc-100 rounded-xl transition-colors text-zinc-600 hover:text-zinc-900"
          title="Thoát phòng thi"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h1 className="font-bold text-zinc-900 text-sm md:text-base truncate max-w-[280px] sm:max-w-md">
            {title}
          </h1>
          <p className="text-[11px] text-zinc-500">
            Chế độ: <span className="font-semibold text-[#932120] uppercase">{mode === 'exam' ? 'Phòng thi giới hạn giờ' : 'Luyện tập tự do'}</span>
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {onToggleNotes && (
          <button
            type="button"
            onClick={onToggleNotes}
            aria-pressed={isNotesOpen}
            title="Mở bảng Highlight & Ghi chú"
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border text-xs font-bold transition-colors cursor-pointer ${
              isNotesOpen
                ? 'border-[#932120] bg-rose-50 text-[#932120]'
                : 'border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-100'
            }`}
          >
            <StickyNote className="w-3.5 h-3.5 shrink-0" />
            <span className="hidden md:inline">Ghi chú</span>
            {notesCount > 0 && (
              <span className="px-1.5 py-0.2 rounded-full bg-[#932120] text-white text-[10px] font-extrabold tabular-nums">
                {notesCount}
              </span>
            )}
          </button>
        )}

        <ExamTabularTimer
          mode={mode}
          timerSeconds={mode === 'exam' && examPhase === 'review' ? reviewSeconds : examPhase === 'expired' ? 0 : timerSeconds}
          capSeconds={mode === 'exam' && examPhase === 'audio' ? initialExamSeconds : undefined}
          prefixText={mode === 'exam' && examPhase === 'audio' ? `Section ${activeAudioSectionNumber}/${totalSections} ·` : undefined}
          isReviewPhase={mode === 'exam' && examPhase === 'review'}
          overrideLabel={
            mode === 'exam' && examPhase === 'review'
              ? `Kiểm tra cuối giờ: ${formatDisplayTime(reviewSeconds)}`
              : mode === 'exam' && examPhase === 'expired'
                ? '00:00'
                : undefined
          }
        />

        <button 
          onClick={onSubmit}
          className="flex items-center gap-2 bg-[#932120] text-white px-5 py-2 rounded-xl text-sm font-bold hover:bg-[#7a1a19] shadow-md transition-all active:scale-95"
        >
          <Send className="w-4 h-4" /> Nộp bài
        </button>
      </div>
    </div>
  );
}
