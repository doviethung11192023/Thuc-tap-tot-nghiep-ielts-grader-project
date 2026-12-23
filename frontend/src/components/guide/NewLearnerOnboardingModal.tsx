"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Calendar, Compass, Loader2, Map as MapIcon, X } from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { useLearningProfile } from "@/hooks/useLearningProfile";
import { useSiteGuideStore } from "@/stores/site-guide-store";

// v2: bản v1 từng bị ghi "đã xem" nhầm cho tài khoản mới đăng nhập sau người khác trong cùng tab
export const ONBOARDING_NUDGE_ID = "onboarding-v2";
const ONBOARDING_PATHS = ["/learning-profile", "/test-practice"];
const BAND_CHOICES = [5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0];
const DEFAULT_TARGET_BAND = 6.5;

/** Chỉ tải hồ sơ khi Learner chưa từng xem màn chào, để người dùng cũ không tốn thêm request. */
export function NewLearnerOnboarding({ pathname }: { pathname: string }) {
  const { user } = useAuth();
  const dismissed = useSiteGuideStore((s) => s.dismissedNudges.includes(ONBOARDING_NUDGE_ID));
  // Chờ tuỳ chọn trên server: đã xem ở máy khác thì không hiện lại
  const prefsReady = useSiteGuideStore((s) => Boolean(s.activeUserId) && s.prefsFetchedUserId === s.activeUserId);

  if (user?.role !== "learner" || dismissed || !prefsReady || !ONBOARDING_PATHS.includes(pathname)) return null;
  return <OnboardingModal />;
}

function OnboardingModal() {
  const router = useRouter();
  const { overview, savingGoal, saveGoals } = useLearningProfile();
  const dismissNudge = useSiteGuideStore((s) => s.dismissNudge);
  const startTour = useSiteGuideStore((s) => s.startTour);
  const [step, setStep] = useState<"goal" | "start">("goal");
  const [target, setTarget] = useState<number>(DEFAULT_TARGET_BAND);
  const [testDate, setTestDate] = useState("");
  const dialogRef = useRef<HTMLDivElement>(null);

  const goalSet = Boolean(overview?.goals?.goal_set);
  const isNewLearner = Boolean(overview) && (overview?.kpis?.total_tests_taken ?? 0) === 0 && !goalSet;
  // Lưu mục tiêu ở bước 1 làm goal_set = true nhưng vẫn phải giữ hộp mở cho bước 2
  const visible = isNewLearner || step === "start";

  useEffect(() => {
    if (overview && !visible) dismissNudge(ONBOARDING_NUDGE_ID);
  }, [overview, visible, dismissNudge]);

  useEffect(() => {
    if (visible) dialogRef.current?.focus();
  }, [visible, step]);

  if (!visible) return null;

  const close = () => dismissNudge(ONBOARDING_NUDGE_ID);
  const canTakePlacement =
    overview?.goals?.placement_enabled !== false && overview?.goals?.can_retake_placement !== false;

  const handleSaveGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    const saved = await saveGoals({
      target_overall: target,
      target_listening: target,
      target_reading: target,
      target_writing: target,
      target_speaking: target,
      ...(testDate ? { test_date: testDate } : {}),
    });
    if (saved) setStep("start");
  };

  const handlePlacement = () => {
    close();
    router.push("/learning-profile/placement");
  };

  const handleTour = () => {
    close();
    startTour("tour-learning-profile");
  };

  return (
    <div
      data-guide-ui="true"
      className="fixed inset-0 z-[110] flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="onboarding-title"
        tabIndex={-1}
        onKeyDown={(e) => { if (e.key === "Escape") close(); }}
        className="w-full max-w-lg max-h-[90dvh] overflow-y-auto rounded-2xl border border-zinc-200 bg-white p-6 shadow-2xl outline-none"
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-xs font-semibold text-zinc-500">Bước {step === "goal" ? 1 : 2}/2</p>
            <h2 id="onboarding-title" className="mt-1 text-xl font-bold text-zinc-900">
              {step === "goal" ? "Chào bạn! Bạn muốn đạt band mấy?" : "Bạn muốn bắt đầu thế nào?"}
            </h2>
            <p className="mt-1 text-sm text-zinc-600">
              {step === "goal"
                ? "MoonLab dùng mục tiêu này để gợi ý bài luyện cho bạn. Bạn đổi lại lúc nào cũng được."
                : "Nếu chưa biết trình độ hiện tại, hãy làm bài kiểm tra trước."}
            </p>
          </div>
          <button
            type="button"
            onClick={close}
            aria-label="Đóng màn chào"
            className="rounded-lg p-1.5 text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {step === "goal" ? (
          <form onSubmit={handleSaveGoal} className="mt-5 space-y-5">
            <div role="radiogroup" aria-label="Band mục tiêu" className="grid grid-cols-4 gap-2 sm:grid-cols-7">
              {BAND_CHOICES.map((band) => (
                <button
                  key={band}
                  type="button"
                  role="radio"
                  aria-checked={target === band}
                  onClick={() => setTarget(band)}
                  className={`min-h-[44px] rounded-xl border text-sm font-bold tabular-nums transition-colors cursor-pointer ${
                    target === band
                      ? "border-[#932120] bg-[#932120] text-white"
                      : "border-zinc-300 bg-white text-zinc-800 hover:border-[#932120]"
                  }`}
                >
                  {band.toFixed(1)}
                </button>
              ))}
            </div>

            <div>
              <label htmlFor="onboarding-test-date" className="mb-1.5 flex items-center gap-1.5 text-sm font-semibold text-zinc-800">
                <Calendar className="h-4 w-4 text-zinc-500" /> Ngày dự kiến thi
                <span className="font-normal text-zinc-500">(chưa biết thì bỏ trống)</span>
              </label>
              <input
                id="onboarding-test-date"
                type="date"
                min={new Date().toISOString().slice(0, 10)}
                value={testDate}
                onChange={(e) => setTestDate(e.target.value)}
                className="w-full rounded-xl border border-zinc-300 bg-white px-3 py-2.5 text-sm text-zinc-800 focus:outline-none focus:ring-2 focus:ring-[#932120]"
              />
            </div>

            <div className="flex items-center justify-between gap-3">
              <button type="button" onClick={close} className="text-sm font-semibold text-zinc-500 hover:text-zinc-800 cursor-pointer">
                Để sau
              </button>
              <button
                type="submit"
                disabled={savingGoal}
                className="inline-flex min-h-[44px] items-center gap-2 rounded-xl bg-[#932120] px-5 text-sm font-bold text-white hover:bg-[#7a1a19] disabled:opacity-60 cursor-pointer"
              >
                Tiếp tục
                {savingGoal ? <Loader2 className="h-4 w-4 animate-spin" /> : <ArrowRight className="h-4 w-4" />}
              </button>
            </div>
          </form>
        ) : (
          <div className="mt-5 space-y-3">
            {canTakePlacement && (
              <StartChoice
                primary
                icon={<Compass className="h-5 w-5" />}
                title="Làm bài kiểm tra đầu vào"
                note="Khoảng 12 phút, gồm 1 phần nghe và 1 bài đọc. Có kết quả ngay."
                onClick={handlePlacement}
              />
            )}
            <StartChoice
              primary={!canTakePlacement}
              icon={<MapIcon className="h-5 w-5" />}
              title="Xem hướng dẫn nhanh"
              note="Khoảng 1 phút, chỉ từng khu vực trên màn hình và cách dùng."
              onClick={handleTour}
            />
            <button type="button" onClick={close} className="w-full py-2 text-sm font-semibold text-zinc-500 hover:text-zinc-800 cursor-pointer">
              Tôi tự khám phá
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function StartChoice({ icon, title, note, primary, onClick }: {
  icon: React.ReactNode;
  title: string;
  note: string;
  primary: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`flex w-full items-center gap-3 rounded-xl border p-4 text-left transition-colors cursor-pointer ${
        primary
          ? "border-[#932120] bg-[#932120] text-white hover:bg-[#7a1a19]"
          : "border-zinc-300 bg-white text-zinc-900 hover:border-[#932120]"
      }`}
    >
      <span className="shrink-0">{icon}</span>
      <span className="min-w-0 flex-1">
        <span className="block text-sm font-bold">{title}</span>
        <span className={`mt-0.5 block text-xs ${primary ? "text-white/85" : "text-zinc-600"}`}>{note}</span>
      </span>
      <ArrowRight className="h-4 w-4 shrink-0" />
    </button>
  );
}
