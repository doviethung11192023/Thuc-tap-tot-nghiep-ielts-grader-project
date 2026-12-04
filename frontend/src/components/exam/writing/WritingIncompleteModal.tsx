"use client";

import React, { useEffect } from 'react';
import { AlertCircle } from 'lucide-react';

export interface WritingTaskSummary {
  taskNum: 1 | 2;
  wordCount: number;
  charCount: number;
  minWords: number;
}

interface WritingIncompleteModalProps {
  isOpen: boolean;
  mode: 'exam' | 'practice';
  tasks: WritingTaskSummary[];
  isSubmitting?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}

export function WritingIncompleteModal({
  isOpen,
  mode,
  tasks,
  isSubmitting = false,
  onCancel,
  onConfirm,
}: WritingIncompleteModalProps) {
  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !isSubmitting) {
        onCancel();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isOpen, isSubmitting, onCancel]);

  if (!isOpen) return null;

  const allEmpty = tasks.length > 0 && tasks.every((t) => t.wordCount === 0);
  const hasEmptyTask = tasks.some((t) => t.wordCount === 0);
  const submitBlocked = allEmpty || isSubmitting;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="writing-confirm-title"
      onClick={(e) => {
        if (e.target === e.currentTarget && !isSubmitting) onCancel();
      }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
    >
      <div className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl animate-in fade-in zoom-in-95">
        <div className="flex items-center gap-3 text-amber-600">
          <div className="w-10 h-10 rounded-full bg-amber-100 flex items-center justify-center shrink-0">
            <AlertCircle className="w-6 h-6 text-amber-700" />
          </div>
          <div>
            <h3 id="writing-confirm-title" className="font-bold text-base text-zinc-900">
              Xác nhận trước khi nộp bài Writing
            </h3>
            <p className="text-xs text-zinc-500">
              {mode === 'exam' ? 'Chế độ Phòng thi (Mock Test) chuẩn IELTS' : 'Chế độ Luyện tập (Practice)'}
            </p>
          </div>
        </div>

        {allEmpty ? (
          <p className="text-xs font-semibold text-red-700 bg-red-50 border border-red-200 rounded-xl px-3 py-2 leading-relaxed">
            Vui lòng nhập nội dung ít nhất 1 task trước khi nộp bài.
          </p>
        ) : (
          <p className="text-xs text-zinc-600 leading-relaxed">
            Theo quy chế IELTS, hệ thống vẫn cho phép nộp bài khi chưa đủ số từ khuyến nghị.
            {hasEmptyTask && (
              <>
                {' '}Phần bỏ trống sẽ nhận <strong>0 điểm</strong>
                {tasks.length > 1 && (
                  <> và ảnh hưởng điểm Overall theo trọng số <strong>(Task 1 + 2 × Task 2) / 3</strong></>
                )}.
              </>
            )}
          </p>
        )}

        <div className="p-3 bg-zinc-50 border border-zinc-200 rounded-xl text-xs space-y-2 font-medium">
          {tasks.map((task) => {
            const isEmpty = task.wordCount === 0;
            const isUnderMin = task.wordCount < task.minWords;
            const statusText = isEmpty
              ? 'Bỏ trống'
              : isUnderMin
                ? `Chưa đủ ${task.minWords} từ`
                : 'Đạt khuyến nghị';
            const statusColor = isEmpty
              ? 'text-red-600'
              : isUnderMin
                ? 'text-amber-700'
                : 'text-emerald-700';

            return (
              <div key={task.taskNum} className="flex items-center justify-between gap-2">
                <div>
                  <span className="font-bold text-zinc-800">Task {task.taskNum}: </span>
                  <span className="text-zinc-600 tabular-nums">
                    {task.wordCount} / {task.minWords} từ · {task.charCount} ký tự
                  </span>
                </div>
                <span className={`${statusColor} font-bold shrink-0`}>{statusText}</span>
              </div>
            );
          })}
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <button
            type="button"
            disabled={isSubmitting}
            onClick={onCancel}
            className="px-4 py-2 bg-zinc-100 hover:bg-zinc-200 disabled:opacity-60 text-zinc-800 text-xs font-bold rounded-xl cursor-pointer disabled:cursor-not-allowed"
          >
            Quay lại viết tiếp
          </button>
          <button
            type="button"
            disabled={submitBlocked}
            onClick={onConfirm}
            className={`px-4 py-2 text-white text-xs font-bold rounded-xl shadow-xs transition-colors ${
              submitBlocked
                ? 'bg-zinc-300 text-zinc-500 cursor-not-allowed shadow-none'
                : 'bg-[#932120] hover:bg-[#7a1a19] cursor-pointer'
            }`}
          >
            {isSubmitting ? 'Đang nộp...' : 'Vẫn nộp bài'}
          </button>
        </div>
      </div>
    </div>
  );
}
