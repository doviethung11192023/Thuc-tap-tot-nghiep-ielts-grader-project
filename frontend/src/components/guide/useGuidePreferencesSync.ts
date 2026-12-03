"use client";

import { useEffect, useRef } from "react";
import apiClient from "@/lib/api-client";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import type { GuidePreferences } from "@/types/site-guide";

export function useGuidePreferencesSync(): void {
  const activeUserId = useSiteGuideStore((s) => s.activeUserId);
  const completedTours = useSiteGuideStore((s) => s.completedTours);
  const dismissedNudges = useSiteGuideStore((s) => s.dismissedNudges);
  const xrayDefault = useSiteGuideStore((s) => s.xrayDefault);
  const activeTab = useSiteGuideStore((s) => s.activeTab);
  const applyServerPrefs = useSiteGuideStore((s) => s.applyServerPrefs);

  const fetchedUserRef = useRef<string | null>(null);
  const syncedJsonRef = useRef<string>("");

  useEffect(() => {
    if (!activeUserId || fetchedUserRef.current === activeUserId) return;
    let cancelled = false;
    const uid = activeUserId;

    apiClient
      .get<{ data: Partial<GuidePreferences> }>("/api/v1/users/me/guide-preferences")
      .then((res) => {
        if (cancelled) return;
        const serverPrefs = res.data?.data;
        if (serverPrefs) {
          applyServerPrefs(uid, serverPrefs);
        }
        const snap = useSiteGuideStore.getState().getPreferencesSnapshot();
        syncedJsonRef.current = JSON.stringify(snap);
        fetchedUserRef.current = uid;
      })
      .catch(() => {
        if (!cancelled) {
          syncedJsonRef.current = JSON.stringify(useSiteGuideStore.getState().getPreferencesSnapshot());
          fetchedUserRef.current = uid;
        }
      });

    return () => {
      cancelled = true;
    };
  }, [activeUserId, applyServerPrefs]);

  useEffect(() => {
    if (!activeUserId || fetchedUserRef.current !== activeUserId) return;
    const payload: GuidePreferences = {
      completed_tours: completedTours,
      dismissed_nudges: dismissedNudges,
      xray_default: xrayDefault,
      last_tab: activeTab,
    };
    const nextJson = JSON.stringify(payload);
    if (nextJson === syncedJsonRef.current) return;

    const timer = window.setTimeout(() => {
      apiClient
        .patch("/api/v1/users/me/guide-preferences", payload)
        .then(() => {
          syncedJsonRef.current = nextJson;
        })
        .catch(() => {
          // Best-effort cross-device sync; localStorage preserves immediate UX state
        });
    }, 900);

    return () => window.clearTimeout(timer);
  }, [activeUserId, completedTours, dismissedNudges, xrayDefault, activeTab]);
}
