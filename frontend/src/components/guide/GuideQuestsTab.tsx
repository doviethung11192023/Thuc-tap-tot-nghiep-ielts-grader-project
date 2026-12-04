"use client";

import React from "react";
import { CheckCircle2, Circle, Compass, Play, Sparkles } from "lucide-react";
import { useLearningProfile } from "@/hooks/useLearningProfile";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import type { GuideMilestoneDef, GuideRole, GuideRolePack } from "@/types/site-guide";

interface GuideQuestsTabProps {
  role: GuideRole;
  pack: GuideRolePack;
}

function StudentLiveMilestones({ milestones }: { milestones: GuideMilestoneDef[] }) {
  const { overview } = useLearningProfile();
  const completedTours = useSiteGuideStore((s) => s.completedTours);
  const startSpotlight = useSiteGuideStore((s) => s.startSpotlight);
  const startTour = useSiteGuideStore((s) => s.startTour);
  const setOpen = useSiteGuideStore((s) => s.setOpen);

  const baselineSource = overview?.goals?.baseline_source;
  const placementDone = Boolean(
    overview?.goals && ((baselineSource && baselineSource !== "unmeasured") || overview.goals.input_band != null)
  );
  const goalDone = Boolean(overview?.goals?.goal_set);
  const practiceDone = Boolean(
    (overview?.kpis?.total_tests_taken ?? 0) > 0 || (overview?.kpis?.total_exercises_studied ?? 0) > 0
  );
  const reviewDone = Boolean(
    completedTours.includes("tour-review-loop") || (overview?.kpis?.total_tests_taken ?? 0) >= 2
  );

  const statusMap: Record<string, boolean> = {
    "ms-placement": placementDone,
    "ms-goal": goalDone,
    "ms-first-practice": practiceDone,
    "ms-active-review": reviewDone,
  };

  return <MilestoneList milestones={milestones} statusMap={statusMap} onAction={(m) => {
    setOpen(false);
    if (m.tourId) startTour(m.tourId);
    else if (m.targetId) startSpotlight(m.targetId);
  }} />;
}

function MilestoneList({
  milestones,
  statusMap,
  onAction,
}: {
  milestones: GuideMilestoneDef[];
  statusMap: Record<string, boolean>;
  onAction: (m: GuideMilestoneDef) => void;
}) {
  const doneCount = milestones.filter((m) => statusMap[m.id]).length;
  const firstPendingId = milestones.find((m) => !statusMap[m.id])?.id;

  return (
    <div className="space-y-2.5">
      <div className="flex items-center justify-between text-xs">
        <span className="font-bold text-slate-800">Lộ trình khởi đầu ({doneCount}/{milestones.length})</span>
        <div className="h-1.5 w-24 rounded-full bg-amber-100 overflow-hidden">
          <div
            className="h-full bg-[#932120] transition-all"
            style={{ width: `${Math.round((doneCount / Math.max(1, milestones.length)) * 100)}%` }}
          />
        </div>
      </div>

      {milestones.map((m) => {
        const done = Boolean(statusMap[m.id]);
        const isNext = !done && m.id === firstPendingId;
        return (
          <div
            key={m.id}
            className={`rounded-xl border p-3 transition-colors ${
              isNext
                ? "border-[#932120]/40 bg-amber-50/70"
                : done
                  ? "border-emerald-200 bg-emerald-50/40"
                  : "border-slate-200 bg-white"
            }`}
          >
            <div className="flex items-start gap-2.5">
              {done ? (
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 mt-0.5" />
              ) : (
                <Circle className={`h-4 w-4 shrink-0 mt-0.5 ${isNext ? "text-[#932120]" : "text-slate-300"}`} />
              )}
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <p className={`text-xs font-bold ${done ? "text-emerald-900 line-through" : "text-slate-900"}`}>
                    {m.stepNumber}. {m.title}
                  </p>
                  {isNext && (
                    <span className="shrink-0 rounded-full bg-amber-200/80 px-2 py-0.5 text-[10px] font-bold text-amber-950">
                      Bước kế tiếp
                    </span>
                  )}
                </div>
                <p className="text-[11px] text-slate-600 mt-0.5 leading-relaxed">{m.description}</p>
                {(m.targetId || m.tourId) && (
                  <button
                    type="button"
                    onClick={() => onAction(m)}
                    className="mt-2 inline-flex min-h-[36px] items-center gap-1 rounded-lg bg-[#932120]/10 px-2.5 text-[11px] font-bold text-[#932120] hover:bg-[#932120]/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
                  >
                    <Compass className="h-3.5 w-3.5" />
                    <span>{m.ctaLabel}</span>
                  </button>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function GuideQuestsTab({ role, pack }: GuideQuestsTabProps) {
  const completedTours = useSiteGuideStore((s) => s.completedTours);
  const startTour = useSiteGuideStore((s) => s.startTour);
  const startSpotlight = useSiteGuideStore((s) => s.startSpotlight);
  const setOpen = useSiteGuideStore((s) => s.setOpen);

  const nonStudentStatus: Record<string, boolean> = {};
  for (const m of pack.milestones) {
    nonStudentStatus[m.id] = Boolean(m.tourId && completedTours.includes(m.tourId));
  }

  return (
    <div className="space-y-4">
      {role === "student" ? (
        <StudentLiveMilestones milestones={pack.milestones} />
      ) : (
        <MilestoneList
          milestones={pack.milestones}
          statusMap={nonStudentStatus}
          onAction={(m) => {
            setOpen(false);
            if (m.tourId) startTour(m.tourId);
            else if (m.targetId) startSpotlight(m.targetId);
          }}
        />
      )}

      <div className="border-t border-slate-200 pt-3 space-y-2">
        <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
          <Sparkles className="h-3.5 w-3.5 text-[#932120]" />
          <span>Tour hướng dẫn tương tác</span>
        </div>

        {pack.tours.map((tour) => {
          const isDone = completedTours.includes(tour.id);
          return (
            <div key={tour.id} className="rounded-xl border border-slate-200 bg-white p-3">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-xs font-bold text-slate-900">{tour.title}</p>
                  <p className="text-[11px] text-slate-600 mt-0.5">{tour.summary}</p>
                </div>
                <span className="shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                  {tour.estimatedTime}
                </span>
              </div>
              <div className="mt-2.5 flex items-center justify-between gap-2">
                {isDone ? (
                  <span className="text-[11px] font-semibold text-emerald-700">✓ Đã xem qua</span>
                ) : (
                  <span className="text-[11px] text-slate-500">{tour.steps.length} bước chỉ điểm</span>
                )}
                <button
                  type="button"
                  onClick={() => startTour(tour.id)}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-[#932120] px-3 text-xs font-bold text-white hover:bg-[#7A1B1A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
                >
                  <Play className="h-3.5 w-3.5" />
                  <span>{isDone ? "Xem lại" : "Bắt đầu"}</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
