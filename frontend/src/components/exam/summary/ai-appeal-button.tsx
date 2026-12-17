'use client';

import { useState } from 'react';
import { Loader2, Scale } from 'lucide-react';

/** Server trả trong summary: Learner còn được AI chấm lại bài này không (tối đa 2 lần AI chấm xong). */
export interface AiRegradeStatus {
  allowed: boolean;
  left: number;
  reason: string;
}

interface AiAppealButtonProps {
  regrade?: AiRegradeStatus | null;
  loading: boolean;
  onConfirm: () => void;
}

/**
 * Phúc khảo bằng AI cho bài đã có điểm: một lượt duy nhất, kết quả mới thay điểm hiện tại.
 * Hai bước (bấm rồi xác nhận) vì lượt không hoàn lại.
 */
export function AiAppealButton({ regrade, loading, onConfirm }: AiAppealButtonProps) {
  const [confirming, setConfirming] = useState(false);
  if (!regrade) return null;

  if (!regrade.allowed) {
    return regrade.left === 0 ? (
      <p className="text-[11px] text-zinc-500">Bài đã được AI phúc khảo, không còn lượt chấm lại.</p>
    ) : null;
  }

  if (!confirming) {
    return (
      <button
        type="button"
        onClick={() => setConfirming(true)}
        className="min-h-[44px] inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-[#932120] text-[#932120] hover:bg-rose-50 text-xs font-bold transition-colors"
      >
        <Scale className="w-4 h-4" />
        <span>Phúc khảo bằng AI (còn {regrade.left} lượt)</span>
      </button>
    );
  }

  return (
    <div className="inline-flex flex-wrap items-center justify-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
      <span>Điểm phúc khảo sẽ thay điểm hiện tại và không hoàn lượt. Tiếp tục?</span>
      <button
        type="button"
        onClick={onConfirm}
        disabled={loading}
        className="min-h-[36px] inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-[#932120] hover:bg-[#7a1a19] text-white font-bold disabled:opacity-60"
      >
        {loading && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
        <span>Phúc khảo</span>
      </button>
      <button
        type="button"
        onClick={() => setConfirming(false)}
        disabled={loading}
        className="min-h-[36px] px-3 py-1 rounded-lg text-amber-900 hover:bg-amber-100 font-semibold"
      >
        Huỷ
      </button>
    </div>
  );
}
