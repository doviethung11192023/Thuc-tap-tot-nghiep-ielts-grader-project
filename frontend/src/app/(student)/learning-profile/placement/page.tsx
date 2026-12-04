"use client";

import React, { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";
import { getPlacementStatus, startPlacementSession, submitPlacementSession } from "@/services/learning-profile";
import { extractApiErrorMessage } from "@/lib/api-error";
import type { PlacementSessionStart, PlacementStatusData, PlacementSubmitResult } from "@/types/learning-profile";
import { PlacementIntroCard } from "@/components/learning-profile/placement/PlacementIntroCard";
import { PlacementSectionRunner } from "@/components/learning-profile/placement/PlacementSectionRunner";
import { PlacementResultView } from "@/components/learning-profile/placement/PlacementResultView";

export default function QuickPlacementPage() {
  const [status, setStatus] = useState<PlacementStatusData | null>(null);
  const [session, setSession] = useState<PlacementSessionStart | null>(null);
  const [result, setResult] = useState<PlacementSubmitResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const loadStatus = async () => {
    setLoading(true);
    try {
      const data = await getPlacementStatus();
      setStatus(data);
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, "Không tải được trạng thái kiểm tra đầu vào"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleStart = async () => {
    setStarting(true);
    try {
      const started = await startPlacementSession();
      setSession(started);
      setResult(null);
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, "Không thể tạo phiên kiểm tra đầu vào"));
    } finally {
      setStarting(false);
    }
  };

  const handleSubmit = async (
    listeningAnswers: Record<string, string | string[]>,
    readingAnswers: Record<string, string | string[]>,
    timeSpentSec: number
  ) => {
    if (!session) return;
    setSubmitting(true);
    try {
      const res = await submitPlacementSession(session.session_id, {
        listening_answers: listeningAnswers,
        reading_answers: readingAnswers,
        time_spent_sec: timeSpentSec,
      });
      setResult(res);
      setSession(null);
      toast.success(`Đã chốt Baseline Band ${Number(res.overall_band).toFixed(1)}!`);
    } catch (err: unknown) {
      toast.error(extractApiErrorMessage(err, "Nộp bài thất bại"));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading || !status) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-2 text-zinc-500 text-xs font-semibold">
        <Loader2 className="w-8 h-8 animate-spin text-[#932120]" />
        <span>Đang tải cấu hình Quick Placement...</span>
      </div>
    );
  }

  if (result) {
    return <PlacementResultView result={result} />;
  }

  if (session) {
    return <PlacementSectionRunner session={session} submitting={submitting} onSubmit={handleSubmit} />;
  }

  return <PlacementIntroCard status={status} starting={starting} onStart={handleStart} />;
}
