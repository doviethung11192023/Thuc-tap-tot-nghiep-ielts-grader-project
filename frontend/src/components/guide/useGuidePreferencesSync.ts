"use client";

import { useEffect } from "react";
import apiClient from "@/lib/api-client";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import type { GuidePreferences } from "@/types/site-guide";

const PREFS_SYNC_SESSION_PREFIX = "moonlab_guide_prefs_synced:";
const inFlightPrefsFetch = new Map<string, Promise<void>>();

function isSessionPrefsSynced(userId: string): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.sessionStorage.getItem(`${PREFS_SYNC_SESSION_PREFIX}${userId}`) === "1";
  } catch {
    return false;
  }
}

function markSessionPrefsSynced(userId: string): void {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(`${PREFS_SYNC_SESSION_PREFIX}${userId}`, "1");
  } catch {
    // Ignore storage errors
  }
}

export function useGuidePreferencesSync(): void {
  const activeUserId = useSiteGuideStore((s) => s.activeUserId);
  const prefsFetchedUserId = useSiteGuideStore((s) => s.prefsFetchedUserId);
  const lastSyncedPrefsJson = useSiteGuideStore((s) => s.lastSyncedPrefsJson);
  const completedTours = useSiteGuideStore((s) => s.completedTours);
  const dismissedNudges = useSiteGuideStore((s) => s.dismissedNudges);
  const xrayDefault = useSiteGuideStore((s) => s.xrayDefault);
  const activeTab = useSiteGuideStore((s) => s.activeTab);
  const applyServerPrefs = useSiteGuideStore((s) => s.applyServerPrefs);
  const markPrefsSynced = useSiteGuideStore((s) => s.markPrefsSynced);

  useEffect(() => {
    if (!activeUserId || prefsFetchedUserId === activeUserId) return;
    const uid = activeUserId;

    if (isSessionPrefsSynced(uid)) {
      const snap = useSiteGuideStore.getState().getPreferencesSnapshot();
      markPrefsSynced(uid, JSON.stringify(snap));
      return;
    }

    let task = inFlightPrefsFetch.get(uid);
    if (!task) {
      task = apiClient
        .get<{ data: Partial<GuidePreferences> }>("/api/v1/users/me/guide-preferences")
        .then((res) => {
          const serverPrefs = res.data?.data;
          if (serverPrefs) {
            applyServerPrefs(uid, serverPrefs);
          }
          markSessionPrefsSynced(uid);
          const snap = useSiteGuideStore.getState().getPreferencesSnapshot();
          markPrefsSynced(uid, JSON.stringify(snap));
        })
        .catch(() => {
          const snap = useSiteGuideStore.getState().getPreferencesSnapshot();
          markPrefsSynced(uid, JSON.stringify(snap));
        })
        .finally(() => {
          if (inFlightPrefsFetch.get(uid) === task) {
            inFlightPrefsFetch.delete(uid);
          }
        });
      inFlightPrefsFetch.set(uid, task);
    }
  }, [activeUserId, prefsFetchedUserId, applyServerPrefs, markPrefsSynced]);

  useEffect(() => {
    if (!activeUserId || prefsFetchedUserId !== activeUserId) return;
    const payload: GuidePreferences = {
      completed_tours: completedTours,
      dismissed_nudges: dismissedNudges,
      xray_default: xrayDefault,
      last_tab: activeTab,
    };
    const nextJson = JSON.stringify(payload);
    if (nextJson === lastSyncedPrefsJson) return;

    const uid = activeUserId;
    const timer = window.setTimeout(() => {
      apiClient
        .patch("/api/v1/users/me/guide-preferences", payload)
        .then(() => {
          markPrefsSynced(uid, nextJson);
        })
        .catch(() => {
          // Best-effort cross-device sync; localStorage preserves immediate UX state
        });
    }, 900);

    return () => window.clearTimeout(timer);
  }, [
    activeUserId,
    prefsFetchedUserId,
    lastSyncedPrefsJson,
    completedTours,
    dismissedNudges,
    xrayDefault,
    activeTab,
    markPrefsSynced,
  ]);
}
