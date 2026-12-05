"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Loader2, ShieldAlert } from "lucide-react";
import { startRandomMock, type MockSkill } from "@/services/student-test-practice";

interface MockEntryRedirectNoticeProps {
  skill: MockSkill;
  message: string;
  returnUrl?: string;
}

export function MockEntryRedirectNotice({
  skill,
  message,
  returnUrl,
}: MockEntryRedirectNoticeProps) {
  const router = useRouter();
  const [starting, setStarting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleStartMock = async () => {
    setStarting(true);
    setErrorMsg(null);
    try {
      const res = await startRandomMock(skill);
      const returnQuery = returnUrl ? `&returnUrl=${encodeURIComponent(returnUrl)}` : "";
      router.replace(`/test-practice/${skill}/${res.test_id}?mode=exam${returnQuery}`);
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      setErrorMsg(
        typeof detail === "string"
          ? detail
          : "Không thể bắt đầu lượt thi thử mới. Vui lòng quay lại trang Luyện thi."
      );
      setStarting(false);
    }
  };

  return (
    <div className="min-h-[60vh] flex items-center justify-center p-6">
      <div className="max-w-md w-full rounded-2xl border border-amber-200 bg-white p-6 shadow-sm text-center space-y-4">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-amber-50 text-amber-700">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <div className="space-y-1.5">
          <h2 className="text-base font-bold text-zinc-900">
            Cần khởi tạo từ mục Thi thử
          </h2>
          <p className="text-sm text-zinc-600 leading-relaxed">{message}</p>
        </div>

        {errorMsg && (
          <p
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700"
          >
            {errorMsg}
          </p>
        )}

        <div className="flex flex-col sm:flex-row items-center justify-center gap-2.5 pt-1">
          <button
            type="button"
            disabled={starting}
            onClick={() => void handleStartMock()}
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl bg-[#932120] px-4 py-2.5 text-sm font-bold text-white hover:bg-[#7a1a19] disabled:opacity-60 transition-colors cursor-pointer"
          >
            {starting ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <ArrowRight className="h-4 w-4" />
            )}
            <span>Bắt đầu Thi thử ngay</span>
          </button>
          <Link
            href={returnUrl || "/test-practice"}
            className="w-full sm:w-auto inline-flex items-center justify-center rounded-xl border border-zinc-200 bg-white px-4 py-2.5 text-sm font-semibold text-zinc-700 hover:bg-zinc-50 transition-colors"
          >
            Quay lại trang Luyện thi
          </Link>
        </div>
      </div>
    </div>
  );
}
