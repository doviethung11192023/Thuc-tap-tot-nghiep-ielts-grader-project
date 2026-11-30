"use client";

import React from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, Clock, Compass, Headphones, BookOpen, ShieldCheck, Sparkles, AlertTriangle, Loader2 } from "lucide-react";
import type { PlacementStatusData } from "@/types/learning-profile";
import { getBaselineMeta } from "../baseline-meta";

interface PlacementIntroCardProps {
  status: PlacementStatusData;
  starting: boolean;
  onStart: () => void;
}

export function PlacementIntroCard({ status, starting, onStart }: PlacementIntroCardProps) {
  const baselineMeta = getBaselineMeta(status.baseline.baseline_source);
  const cfg = status.config;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/learning-profile"
          className="inline-flex items-center gap-1.5 text-xs sm:text-sm font-bold text-zinc-600 hover:text-[#932120] transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Quay lại Learning Profile</span>
        </Link>
        <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border ${baselineMeta.badgeClass}`}>
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>{baselineMeta.label}</span>
        </span>
      </div>

      <div className="bg-white rounded-3xl border border-zinc-200 p-6 sm:p-8 shadow-xs space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-50 border border-sky-200 text-sky-800 text-xs font-bold">
              <Compass className="w-3.5 h-3.5" />
              <span>Quick Placement Assessment • Chuẩn hóa dữ liệu đầu vào</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-black text-zinc-900 tracking-tight">
              Đo Trình Độ Đầu Vào Nhanh (~{cfg.duration_minutes} phút)
            </h1>
            <p className="text-xs sm:text-sm text-zinc-600 leading-relaxed">
              Thay vì chọn tay cảm tính, hệ thống đánh giá nhanh qua <strong>1 Section Listening (~{cfg.listening_questions_target} câu)</strong> và{" "}
              <strong>1 Passage Reading (~{cfg.reading_questions_target} câu)</strong>, sau đó hiệu chỉnh bằng{" "}
              <strong>Rasch 1PL IRT</strong> để chốt Baseline khách quan cho Lộ trình &amp; Huy hiệu.
            </p>
          </div>

          <div className="bg-zinc-50 border border-zinc-200 rounded-2xl p-4 min-w-[210px] text-center space-y-1">
            <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">Đầu vào hiện tại</span>
            <div className="text-3xl font-black text-[#932120] tabular-nums">
              {status.baseline.input_band !== null ? status.baseline.input_band.toFixed(1) : "Chưa đo"}
            </div>
            <div className="text-[11px] font-semibold text-zinc-600">{baselineMeta.shortLabel}</div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="p-4 rounded-2xl bg-amber-50/70 border border-amber-200/80 space-y-1.5">
            <div className="flex items-center gap-2 font-black text-amber-900">
              <Headphones className="w-4 h-4 text-amber-700" />
              <span>Bước 1: Nghe hiểu (~{cfg.listening_questions_target} câu)</span>
            </div>
            <p className="text-amber-950/80">1 đoạn audio IELTS chuẩn với câu hỏi thực tế từ kho đề đã kiểm định.</p>
          </div>
          <div className="p-4 rounded-2xl bg-emerald-50/70 border border-emerald-200/80 space-y-1.5">
            <div className="flex items-center gap-2 font-black text-emerald-900">
              <BookOpen className="w-4 h-4 text-emerald-700" />
              <span>Bước 2: Đọc hiểu (~{cfg.reading_questions_target} câu)</span>
            </div>
            <p className="text-emerald-950/80">1 bài đọc học thuật theo format chia đôi màn hình bài đọc &amp; câu hỏi.</p>
          </div>
          <div className="p-4 rounded-2xl bg-sky-50/70 border border-sky-200/80 space-y-1.5">
            <div className="flex items-center gap-2 font-black text-sky-900">
              <Sparkles className="w-4 h-4 text-sky-700" />
              <span>Bước 3: Chấm tức thì &amp; Khóa Baseline</span>
            </div>
            <p className="text-sky-950/80">Quy đổi chuẩn Cambridge + Rasch IRT và mở đề xuất Writing/Speaking AI tùy chọn.</p>
          </div>
        </div>

        {!status.enabled ? (
          <div className="rounded-2xl bg-rose-50 border border-rose-200 p-4 text-xs font-semibold text-rose-800 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>Tính năng Placement Test hiện đang tạm khóa bởi Quản trị viên. Bạn vẫn có thể làm bài bất kỳ và hệ thống sẽ tự động khóa Baseline ở bài hợp lệ đầu tiên.</span>
          </div>
        ) : !status.can_retake ? (
          <div className="rounded-2xl bg-amber-50 border border-amber-200 p-4 text-xs font-semibold text-amber-900 flex items-center gap-2">
            <Clock className="w-4 h-4 shrink-0" />
            <span>
              Bạn đã hoàn thành Placement Test gần đây (chu kỳ {cfg.retake_cooldown_days} ngày). Có thể đo lại sau ngày{" "}
              <strong>{status.next_retake_at ? status.next_retake_at.slice(0, 10) : "--"}</strong>.
            </span>
          </div>
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-4 pt-2 border-t border-zinc-100">
          <div className="text-xs text-zinc-500 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>Cần trả lời tối thiểu {Math.round(cfg.min_answered_ratio * 100)}% tổng số câu để chốt kết quả.</span>
          </div>
          <button
            type="button"
            disabled={!status.enabled || !status.can_retake || starting}
            onClick={onStart}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#932120] hover:bg-[#7a1a19] text-white text-sm font-bold shadow-sm cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {starting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Compass className="w-4 h-4" />}
            <span>{starting ? "Đang tạo đề chẩn đoán..." : "Bắt Đầu Kiểm Tra Ngay"}</span>
          </button>
        </div>
      </div>
    </div>
  );
}
