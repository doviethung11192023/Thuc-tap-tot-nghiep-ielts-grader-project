"use client";

import React, { useEffect, useState } from "react";
import { X } from "lucide-react";
import { useLearningProfile } from "@/hooks/useLearningProfile";
import { useSiteGuideConfig } from "@/hooks/useSiteGuideConfig";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import { GuideDrawerPanel } from "./GuideDrawerPanel";
import { GuideMascotLauncher } from "./GuideMascotLauncher";
import { GuideSpotlightOverlay } from "./GuideSpotlightOverlay";
import { GuideXRayController } from "./GuideXRayController";
import { useGuidePreferencesSync } from "./useGuidePreferencesSync";
import type { GuideRole, GuideRolePack } from "@/types/site-guide";

const EXAM_ROOM_PATH_RE = /^\/test-practice\/(reading|listening|writing|speaking)\/[^/]+/;

interface GuideRuntimeLayerProps {
  role: GuideRole;
  pathname: string;
  showFloatingLauncher: boolean;
}

async function loadRolePack(role: GuideRole): Promise<GuideRolePack> {
  if (role === "admin") {
    try {
      const mod = await import("./packs/admin-guide-pack");
      return mod.ADMIN_GUIDE_PACK;
    } catch {
      // Fallback until Phase 3 adds admin pack
    }
  }
  if (role === "expert") {
    try {
      const mod = await import("./packs/expert-guide-pack");
      return mod.EXPERT_GUIDE_PACK;
    } catch {
      // Fallback until Phase 3 adds expert pack
    }
  }
  const mod = await import("./packs/student-guide-pack");
  return mod.STUDENT_GUIDE_PACK;
}

function NewLearnerNudge({
  onOpen,
  onDismiss,
}: {
  onOpen: () => void;
  onDismiss: () => void;
}) {
  const { overview } = useLearningProfile();
  if (!overview) return null;
  const isNewLearner = (overview.kpis?.total_tests_taken ?? 0) === 0 && !overview.goals?.goal_set;
  if (!isNewLearner) return null;

  return (
    <div
      data-guide-ui="true"
      className="fixed bottom-20 right-5 z-[95] hidden sm:flex items-center gap-2.5 rounded-2xl border border-amber-300 bg-[#FFFDFB] px-3.5 py-2.5 shadow-xl max-w-[300px]"
    >
      <div className="min-w-0 flex-1">
        <p className="text-xs font-bold text-[#932120]">Mới đến MoonLab?</p>
        <p className="text-[11px] text-slate-600 mt-0.5">
          Xem lộ trình 4 bước để đo Band và đặt mục tiêu chuẩn.
        </p>
        <button
          type="button"
          onClick={onOpen}
          className="mt-1.5 text-[11px] font-bold text-[#932120] hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] rounded"
        >
          Mở MoonBot Hướng dẫn →
        </button>
      </div>
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Ẩn gợi ý MoonBot"
        className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}

export function GuideRuntimeLayer({ role, pathname, showFloatingLauncher }: GuideRuntimeLayerProps) {
  useGuidePreferencesSync();
  const { config: guideCfg } = useSiteGuideConfig();
  const [pack, setPack] = useState<GuideRolePack | null>(null);
  const open = useSiteGuideStore((s) => s.open);
  const setOpen = useSiteGuideStore((s) => s.setOpen);
  const dismissedNudges = useSiteGuideStore((s) => s.dismissedNudges);
  const dismissNudge = useSiteGuideStore((s) => s.dismissNudge);

  useEffect(() => {
    let cancelled = false;
    loadRolePack(role).then((loaded) => {
      if (!cancelled) setPack(loaded);
    });
    return () => {
      cancelled = true;
    };
  }, [role]);

  if (!pack || !guideCfg.enabled || !guideCfg.enabled_roles.includes(role)) return null;

  const canShowNudge =
    role === "student" &&
    showFloatingLauncher &&
    !open &&
    pathname === "/learning-profile" &&
    !EXAM_ROOM_PATH_RE.test(pathname) &&
    !dismissedNudges.includes("welcome-v1");

  return (
    <div id="moonbot-guide-root">
      {showFloatingLauncher && !open && (
        <GuideMascotLauncher
          botName={guideCfg.bot_name}
          badgeLabel={guideCfg.badge_label}
          mascotUrl={guideCfg.mascot_url}
          speed={guideCfg.mascot_speed}
          enabled={guideCfg.mascot_animation_enabled}
          onOpen={() => setOpen(true)}
        />
      )}

      {canShowNudge && (
        <NewLearnerNudge
          onOpen={() => {
            dismissNudge("welcome-v1");
            setOpen(true);
          }}
          onDismiss={() => dismissNudge("welcome-v1")}
        />
      )}

      <GuideDrawerPanel role={role} pack={pack} currentPath={pathname} guideConfig={guideCfg} />
      <GuideSpotlightOverlay role={role} pack={pack} />
      <GuideXRayController role={role} pack={pack} />
    </div>
  );
}
