"use client";

import React, { useEffect, useState } from "react";
import { FlaskConical, CheckCircle2, Info, X, Loader2 } from "lucide-react";
import { getResearchConsent, updateResearchConsent } from "@/services/learning-profile";
import type { ResearchConsentStatus } from "@/types/learning-profile";

const DISMISS_KEY = "moonlab_research_consent_dismissed_at";
const DISMISS_TTL_MS = 7 * 24 * 60 * 60 * 1000;

function readDismissed(): boolean {
  try {
    const raw = localStorage.getItem(DISMISS_KEY);
    if (!raw) return false;
    const ts = Number(raw);
    return Number.isFinite(ts) && Date.now() - ts < DISMISS_TTL_MS;
  } catch {
    return false;
  }
}

interface ResearchConsentCardProps {
  onConsentChange: () => void;
}

export function ResearchConsentCard({ onConsentChange }: ResearchConsentCardProps) {
  const [consent, setConsent] = useState<ResearchConsentStatus | null>(null);
  const [dismissed, setDismissed] = useState(false);
  const [saving, setSaving] = useState(false);
  const [confirmWithdraw, setConfirmWithdraw] = useState(false);
  const [showFullModal, setShowFullModal] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await getResearchConsent();
        if (!cancelled) {
          setConsent(res);
          setDismissed(readDismissed());
        }
      } catch {
        // Bỏ qua lặng lẽ nếu API chưa bật hoặc lỗi mạng thoáng qua
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  if (!consent) return null;
  const isConsented = consent.status === "consented";
  if (!isConsented && (!consent.experiment_active || dismissed)) return null;

  const handleAction = async (action: "accept" | "withdraw") => {
    if (saving) return;
    setSaving(true);
    setErrorMsg(null);
    try {
      const updated = await updateResearchConsent({ action, consent_version: consent.consent_version });
      setConsent(updated);
      setConfirmWithdraw(false);
      if (action === "accept") {
        try {
          localStorage.removeItem(DISMISS_KEY);
        } catch {
          // ignore storage failure
        }
      }
      onConsentChange();
    } catch {
      setErrorMsg("Không lưu được lựa chọn đồng thuận. Vui lòng thử lại.");
    } finally {
      setSaving(false);
    }
  };

  const handleDismiss = () => {
    try {
      localStorage.setItem(DISMISS_KEY, String(Date.now()));
    } catch {
      // ignore storage failure
    }
    setDismissed(true);
  };

  return (
    <>
      <div className="bg-white rounded-2xl border border-zinc-200/90 p-4 shadow-2xs space-y-2.5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="flex items-start gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-rose-50 text-[#932120] border border-rose-200 flex items-center justify-center shrink-0">
              {isConsented ? <CheckCircle2 className="w-4 h-4" /> : <FlaskConical className="w-4 h-4" />}
            </div>
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <h4 className="text-xs sm:text-sm font-bold text-zinc-900">
                  Nghiên cứu cải tiến lộ trình luyện thi IELTS (MoonLab IELTS)
                </h4>
                {isConsented && (
                  <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 text-[10px] font-bold">
                    Đang tham gia
                  </span>
                )}
              </div>
              <p className="text-xs text-zinc-600 leading-relaxed">
                {isConsented
                  ? "Bạn đang tham gia nghiên cứu trong 4 tuần. Dữ liệu phân tích được ẩn danh bằng mã băm một chiều (HMAC) và bạn có thể rút lui bất kỳ lúc nào."
                  : "Nhóm nghiên cứu đánh giá chất lượng gợi ý bài luyện trong 4 tuần: bạn học bình thường (không thêm bài tập hay chi phí), dữ liệu ẩn danh bằng HMAC một chiều, hoàn toàn tự nguyện và có thể rút lui bất kỳ lúc nào."}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setShowFullModal(true)}
            className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#932120] hover:underline cursor-pointer shrink-0"
          >
            <Info className="w-3.5 h-3.5" /> Xem đầy đủ
          </button>
        </div>

        {errorMsg && <p className="text-xs text-red-700 font-medium">{errorMsg}</p>}

        <div className="flex flex-wrap items-center gap-2 pt-0.5">
          {!isConsented ? (
            <>
              <button
                type="button"
                disabled={saving}
                onClick={() => handleAction("accept")}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-[#932120] hover:bg-[#7a1a19] disabled:opacity-60 text-white text-xs font-bold cursor-pointer"
              >
                {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                Đồng ý tham gia
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={handleDismiss}
                className="px-3 py-1.5 rounded-xl border border-zinc-200 text-zinc-700 hover:bg-zinc-50 text-xs font-semibold cursor-pointer"
              >
                Để sau
              </button>
            </>
          ) : confirmWithdraw ? (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-zinc-700 font-medium">Xác nhận dừng tham gia nghiên cứu?</span>
              <button
                type="button"
                disabled={saving}
                onClick={() => handleAction("withdraw")}
                className="inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-[#932120] text-white text-xs font-bold cursor-pointer"
              >
                {saving && <Loader2 className="w-3 h-3 animate-spin" />} Xác nhận rút
              </button>
              <button type="button" disabled={saving} onClick={() => setConfirmWithdraw(false)} className="px-3 py-1 rounded-lg border border-zinc-200 text-xs font-semibold text-zinc-700 cursor-pointer">
                Huỷ
              </button>
            </div>
          ) : (
            <button type="button" disabled={saving} onClick={() => setConfirmWithdraw(true)} className="px-3 py-1 rounded-xl border border-zinc-200 text-zinc-700 hover:bg-zinc-50 text-xs font-semibold cursor-pointer">
              Rút khỏi nghiên cứu
            </button>
          )}
        </div>
      </div>
      {showFullModal && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-5 shadow-xl space-y-3 border border-zinc-200 max-h-[85vh] overflow-y-auto">
            <div className="flex items-start justify-between gap-3">
              <h3 className="text-sm font-black text-zinc-900">Phiếu thông tin & đồng ý tham gia nghiên cứu</h3>
              <button type="button" onClick={() => setShowFullModal(false)} className="text-zinc-500 hover:text-zinc-900 cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            <div className="text-xs text-zinc-700 space-y-2 leading-relaxed">
              <p><strong>1. Mục đích:</strong> Đánh giá và cải thiện chất lượng gợi ý bài luyện thi IELTS trên nền tảng MoonLab IELTS.</p>
              <p><strong>2. Bạn làm gì:</strong> Học và luyện thi bình thường trong 4 tuần; không phát sinh bài tập hay chi phí bắt buộc nào thêm. Mọi đề luyện hoặc thứ tự lộ trình hiển thị đều là các đề hợp lệ trên nền tảng.</p>
              <p><strong>3. Dữ liệu thu thập:</strong> Lượt hiển thị gợi ý, lượt chọn/bắt đầu bài và kết quả chấm bài được ẩn danh bằng mã băm một chiều (HMAC), tách biệt khỏi tên và email cá nhân; báo cáo chỉ trình bày số liệu tổng hợp.</p>
              <p><strong>4. Quyền lợi & tự nguyện:</strong> Tham gia hoàn toàn tự nguyện; không tham gia không ảnh hưởng bất kỳ tính năng nào. Bạn có thể rút lui bất kỳ lúc nào ngay tại trang này.</p>
              <p><strong>5. Liên hệ:</strong> Yêu cầu giải đáp hoặc xoá dữ liệu xin liên hệ nhóm nghiên cứu qua email: <code>[email nhóm]</code>.</p>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
