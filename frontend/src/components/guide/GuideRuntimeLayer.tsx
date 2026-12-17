"use client";

import React, { useEffect, useState } from "react";
import { useSiteGuideConfig } from "@/hooks/useSiteGuideConfig";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import { GuideDrawerPanel } from "./GuideDrawerPanel";
import { GuideMascotLauncher } from "./GuideMascotLauncher";
import { GuideSpotlightOverlay } from "./GuideSpotlightOverlay";
import { GuideXRayController } from "./GuideXRayController";
import { NewLearnerOnboarding } from "./NewLearnerOnboardingModal";
import { useGuidePreferencesSync } from "./useGuidePreferencesSync";
import type { GuideRole, GuideRolePack } from "@/types/site-guide";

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

export function GuideRuntimeLayer({ role, pathname, showFloatingLauncher }: GuideRuntimeLayerProps) {
  useGuidePreferencesSync();
  const { config: guideCfg } = useSiteGuideConfig();
  const [pack, setPack] = useState<GuideRolePack | null>(null);
  const open = useSiteGuideStore((s) => s.open);
  const setOpen = useSiteGuideStore((s) => s.setOpen);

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

      {role === "student" && <NewLearnerOnboarding pathname={pathname} />}

      <GuideDrawerPanel role={role} pack={pack} currentPath={pathname} guideConfig={guideCfg} />
      <GuideSpotlightOverlay role={role} pack={pack} />
      <GuideXRayController role={role} pack={pack} />
    </div>
  );
}
