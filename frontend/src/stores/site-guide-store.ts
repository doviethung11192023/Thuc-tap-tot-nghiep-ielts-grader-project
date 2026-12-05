"use client";

import { useEffect } from "react";
import { create } from "zustand";
import type { GuideActionCommand, GuideChatMessage, GuidePreferences, GuideTab } from "@/types/site-guide";

const STORAGE_PREFIX = "moonlab_guide_v1:";

const DEFAULT_PREFS: GuidePreferences = {
  completed_tours: [],
  dismissed_nudges: [],
  xray_default: false,
  last_tab: "quests",
};

function readLocalPrefs(userId: string): GuidePreferences {
  if (typeof window === "undefined" || !userId) return { ...DEFAULT_PREFS };
  try {
    const raw = window.localStorage.getItem(`${STORAGE_PREFIX}${userId}`);
    if (!raw) return { ...DEFAULT_PREFS };
    const parsed = JSON.parse(raw) as Partial<GuidePreferences>;
    return {
      completed_tours: Array.isArray(parsed.completed_tours) ? parsed.completed_tours.slice(0, 50) : [],
      dismissed_nudges: Array.isArray(parsed.dismissed_nudges) ? parsed.dismissed_nudges.slice(0, 50) : [],
      xray_default: Boolean(parsed.xray_default),
      last_tab: parsed.last_tab === "xray" || parsed.last_tab === "ask" ? parsed.last_tab : "quests",
    };
  } catch {
    return { ...DEFAULT_PREFS };
  }
}

function writeLocalPrefs(userId: string | null, prefs: GuidePreferences): void {
  if (typeof window === "undefined" || !userId) return;
  try {
    window.localStorage.setItem(`${STORAGE_PREFIX}${userId}`, JSON.stringify(prefs));
  } catch {
    // Ignore storage quota errors
  }
}

export function isGuideSuppressed(reasons: Record<string, number>): boolean {
  return Object.values(reasons).some((count) => count > 0);
}

interface SiteGuideState {
  activeUserId: string | null;
  prefsFetchedUserId: string | null;
  lastSyncedPrefsJson: string;
  open: boolean;
  activeTab: GuideTab;
  xrayEnabled: boolean;
  selectedConceptId: string | null;
  activeSpotlightTargetId: string | null;
  activeTourId: string | null;
  activeTourStepIndex: number;
  messages: GuideChatMessage[];
  completedTours: string[];
  dismissedNudges: string[];
  xrayDefault: boolean;
  suppressReasons: Record<string, number>;
  hydrateForUser: (userId: string) => void;
  applyServerPrefs: (userId: string, prefs: Partial<GuidePreferences>) => void;
  markPrefsSynced: (userId: string, json: string) => void;
  getPreferencesSnapshot: () => GuidePreferences;
  clearOnSignOut: () => void;
  setOpen: (open: boolean) => void;
  toggleOpen: () => void;
  setActiveTab: (tab: GuideTab) => void;
  setXrayEnabled: (enabled: boolean) => void;
  openConceptCard: (cardId: string) => void;
  startSpotlight: (targetId: string) => void;
  clearSpotlight: () => void;
  startTour: (tourId: string) => void;
  setTourStep: (index: number) => void;
  completeTour: (tourId: string) => void;
  stopTour: () => void;
  dismissNudge: (nudgeId: string) => void;
  addMessage: (msg: GuideChatMessage) => void;
  appendToMessage: (id: string, delta: string, actions?: GuideActionCommand[]) => void;
  markMessageError: (id: string, text: string) => void;
  setMessageFeedback: (id: string, rating: "up" | "down") => void;
  clearMessages: () => void;
  acquireSuppression: (reason: string) => void;
  releaseSuppression: (reason: string) => void;
}

export const useSiteGuideStore = create<SiteGuideState>((set, get) => ({
  activeUserId: null,
  prefsFetchedUserId: null,
  lastSyncedPrefsJson: "",
  open: false,
  activeTab: "quests",
  xrayEnabled: false,
  selectedConceptId: null,
  activeSpotlightTargetId: null,
  activeTourId: null,
  activeTourStepIndex: 0,
  messages: [],
  completedTours: [],
  dismissedNudges: [],
  xrayDefault: false,
  suppressReasons: {},

  hydrateForUser: (userId) => {
    if (!userId || get().activeUserId === userId) return;
    const prefs = readLocalPrefs(userId);
    set({
      activeUserId: userId,
      activeTab: prefs.last_tab,
      xrayEnabled: prefs.xray_default,
      xrayDefault: prefs.xray_default,
      completedTours: prefs.completed_tours,
      dismissedNudges: prefs.dismissed_nudges,
      messages: [],
      activeSpotlightTargetId: null,
      activeTourId: null,
      activeTourStepIndex: 0,
    });
  },

  applyServerPrefs: (userId, prefs) => {
    if (!userId || (get().activeUserId && get().activeUserId !== userId)) return;
    set((state) => {
      const mergedCompleted = Array.from(
        new Set([...state.completedTours, ...(prefs.completed_tours || [])])
      ).slice(0, 50);
      const mergedDismissed = Array.from(
        new Set([...state.dismissedNudges, ...(prefs.dismissed_nudges || [])])
      ).slice(0, 50);
      const xrayDef = typeof prefs.xray_default === "boolean" ? prefs.xray_default : state.xrayDefault;
      const nextPrefs: GuidePreferences = {
        completed_tours: mergedCompleted,
        dismissed_nudges: mergedDismissed,
        xray_default: xrayDef,
        last_tab: prefs.last_tab || state.activeTab,
      };
      writeLocalPrefs(userId, nextPrefs);
      return {
        activeUserId: userId,
        completedTours: mergedCompleted,
        dismissedNudges: mergedDismissed,
        xrayDefault: xrayDef,
        xrayEnabled: xrayDef || state.xrayEnabled,
        activeTab: nextPrefs.last_tab,
      };
    });
  },

  markPrefsSynced: (userId, json) =>
    set({ prefsFetchedUserId: userId, lastSyncedPrefsJson: json }),

  getPreferencesSnapshot: () => {
    const s = get();
    return {
      completed_tours: s.completedTours,
      dismissed_nudges: s.dismissedNudges,
      xray_default: s.xrayDefault,
      last_tab: s.activeTab,
    };
  },

  clearOnSignOut: () => {
    const prevUserId = get().activeUserId;
    if (typeof window !== "undefined" && prevUserId) {
      try {
        window.sessionStorage.removeItem(`moonlab_guide_prefs_synced:${prevUserId}`);
      } catch {
        // Ignore storage errors
      }
    }
    set({
      activeUserId: null,
      prefsFetchedUserId: null,
      lastSyncedPrefsJson: "",
      open: false,
      activeTab: "quests",
      xrayEnabled: false,
      selectedConceptId: null,
      activeSpotlightTargetId: null,
      activeTourId: null,
      activeTourStepIndex: 0,
      messages: [],
      completedTours: [],
      dismissedNudges: [],
      xrayDefault: false,
    });
  },

  setOpen: (open) => set({ open }),
  toggleOpen: () => set((s) => ({ open: !s.open })),
  setActiveTab: (tab) => {
    set({ activeTab: tab });
    writeLocalPrefs(get().activeUserId, get().getPreferencesSnapshot());
  },

  setXrayEnabled: (enabled) => {
    set({ xrayEnabled: enabled, xrayDefault: enabled });
    writeLocalPrefs(get().activeUserId, get().getPreferencesSnapshot());
  },

  openConceptCard: (cardId) =>
    set({ open: true, activeTab: "xray", selectedConceptId: cardId }),

  startSpotlight: (targetId) =>
    set({ activeSpotlightTargetId: targetId, activeTourId: null, activeTourStepIndex: 0 }),

  clearSpotlight: () => set({ activeSpotlightTargetId: null }),

  startTour: (tourId) =>
    set({ activeTourId: tourId, activeTourStepIndex: 0, activeSpotlightTargetId: null, open: false }),

  setTourStep: (index) => set({ activeTourStepIndex: Math.max(0, index) }),

  completeTour: (tourId) => {
    set((s) => ({
      activeTourId: null,
      activeTourStepIndex: 0,
      completedTours: s.completedTours.includes(tourId) ? s.completedTours : [...s.completedTours, tourId],
    }));
    writeLocalPrefs(get().activeUserId, get().getPreferencesSnapshot());
  },

  stopTour: () => set({ activeTourId: null, activeTourStepIndex: 0 }),

  dismissNudge: (nudgeId) => {
    set((s) => ({
      dismissedNudges: s.dismissedNudges.includes(nudgeId) ? s.dismissedNudges : [...s.dismissedNudges, nudgeId],
    }));
    writeLocalPrefs(get().activeUserId, get().getPreferencesSnapshot());
  },

  addMessage: (msg) => set((s) => ({ messages: [...s.messages.slice(-39), msg] })),
  appendToMessage: (id, delta, actions) =>
    set((s) => ({
      messages: s.messages.map((m) =>
        m.id === id ? { ...m, content: m.content + delta, actions: actions ?? m.actions } : m
      ),
    })),
  markMessageError: (id, text) =>
    set((s) => ({
      messages: s.messages.map((m) => (m.id === id ? { ...m, content: m.content || text, error: true } : m)),
    })),
  setMessageFeedback: (id, rating) =>
    set((s) => ({ messages: s.messages.map((m) => (m.id === id ? { ...m, feedback: rating } : m)) })),
  clearMessages: () => set({ messages: [] }),

  acquireSuppression: (reason) =>
    set((s) => ({
      suppressReasons: { ...s.suppressReasons, [reason]: (s.suppressReasons[reason] || 0) + 1 },
      open: false,
      xrayEnabled: false,
      activeSpotlightTargetId: null,
      activeTourId: null,
    })),
  releaseSuppression: (reason) =>
    set((s) => {
      const nextCount = Math.max(0, (s.suppressReasons[reason] || 1) - 1);
      const next = { ...s.suppressReasons };
      if (nextCount === 0) delete next[reason];
      else next[reason] = nextCount;
      return { suppressReasons: next };
    }),
}));

export function useSuppressSiteGuide(reason: string, active = true): void {
  const acquire = useSiteGuideStore((s) => s.acquireSuppression);
  const release = useSiteGuideStore((s) => s.releaseSuppression);
  useEffect(() => {
    if (!active) return;
    acquire(reason);
    return () => release(reason);
  }, [reason, active, acquire, release]);
}
