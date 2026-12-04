"use client";

import { create } from "zustand";
import type { ExamAnnotation, HighlightColor } from "@/lib/highlight-segments";

const STORAGE_PREFIX = "exam-annotations:v1:";
const LRU_STORAGE_KEY = "exam-annotations:lru:v1";
const MAX_STORED_SESSIONS = 15;
const MAX_ANNOTATIONS_PER_SESSION = 200;
const MAX_NOTE_LENGTH = 2000;
const MAX_SCRATCHPAD_LENGTH = 10000;

export const EMPTY_SCOPE_ANNOTATIONS: ExamAnnotation[] = [];

export interface AnnotationInput {
  id?: string;
  groupId?: string;
  scopeId: string;
  scopeLabel?: string;
  start: number;
  end: number;
  color: HighlightColor;
  quote: string;
  note?: string;
  createdAt?: number;
}

export interface EditAnnotationTarget {
  annotationId: string;
  rect: { left: number; top: number; right: number; bottom: number };
}

interface PersistedAnnotationsPayload {
  items: ExamAnnotation[];
  scratchpad: string;
}

function readPersistedSession(sessionKey: string): PersistedAnnotationsPayload {
  if (typeof window === "undefined" || !sessionKey) return { items: [], scratchpad: "" };
  try {
    const raw = window.localStorage.getItem(STORAGE_PREFIX + sessionKey);
    if (!raw) return { items: [], scratchpad: "" };
    const parsed = JSON.parse(raw) as Partial<PersistedAnnotationsPayload>;
    const items = Array.isArray(parsed.items)
      ? parsed.items.filter(
          (x): x is ExamAnnotation =>
            Boolean(x && typeof x.id === "string" && typeof x.scopeId === "string" && x.start < x.end)
        )
      : [];
    const scratchpad = typeof parsed.scratchpad === "string" ? parsed.scratchpad : "";
    return { items, scratchpad };
  } catch {
    return { items: [], scratchpad: "" };
  }
}

function writePersistedSession(sessionKey: string, items: ExamAnnotation[], scratchpad: string) {
  if (typeof window === "undefined" || !sessionKey) return;
  try {
    const fullKey = STORAGE_PREFIX + sessionKey;
    if (items.length === 0 && !scratchpad.trim()) {
      window.localStorage.removeItem(fullKey);
      return;
    }
    const payload: PersistedAnnotationsPayload = { items, scratchpad };
    window.localStorage.setItem(fullKey, JSON.stringify(payload));

    const lruRaw = window.localStorage.getItem(LRU_STORAGE_KEY);
    const lru = lruRaw ? (JSON.parse(lruRaw) as string[]) : [];
    const nextLru = [...lru.filter((k) => k !== fullKey), fullKey];
    while (nextLru.length > MAX_STORED_SESSIONS) {
      const evicted = nextLru.shift();
      if (evicted) window.localStorage.removeItem(evicted);
    }
    window.localStorage.setItem(LRU_STORAGE_KEY, JSON.stringify(nextLru));
  } catch {
    // localStorage đầy/bị chặn -> giữ trong memory state
  }
}

function indexByScope(items: ExamAnnotation[]): {
  annotationsById: Record<string, ExamAnnotation>;
  byScope: Record<string, ExamAnnotation[]>;
  orderedIds: string[];
} {
  const annotationsById: Record<string, ExamAnnotation> = {};
  const byScope: Record<string, ExamAnnotation[]> = {};
  const orderedIds: string[] = [];

  for (const item of items) {
    annotationsById[item.id] = item;
    orderedIds.push(item.id);
    if (!byScope[item.scopeId]) byScope[item.scopeId] = [];
    byScope[item.scopeId].push(item);
  }
  return { annotationsById, byScope, orderedIds };
}

function makeId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `hl-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

interface ExamAnnotationsStore {
  sessionKey: string;
  annotationsById: Record<string, ExamAnnotation>;
  byScope: Record<string, ExamAnnotation[]>;
  orderedIds: string[];
  scratchpad: string;
  editTarget: EditAnnotationTarget | null;

  initSession: (sessionKey: string) => void;
  addAnnotations: (inputs: AnnotationInput[]) => { createdIds: string[]; limitReached: boolean };
  updateAnnotation: (id: string, patch: { color?: HighlightColor; note?: string }) => void;
  removeAnnotation: (id: string) => void;
  clearAllHighlights: () => void;
  setScratchpad: (text: string) => void;
  openEditTarget: (target: EditAnnotationTarget) => void;
  closeEditTarget: () => void;
}

export const useExamAnnotationsStore = create<ExamAnnotationsStore>((set, get) => ({
  sessionKey: "",
  annotationsById: {},
  byScope: {},
  orderedIds: [],
  scratchpad: "",
  editTarget: null,

  initSession: (sessionKey) => {
    if (!sessionKey || get().sessionKey === sessionKey) return;
    const { items, scratchpad } = readPersistedSession(sessionKey);
    const indexed = indexByScope(items.slice(-MAX_ANNOTATIONS_PER_SESSION));
    set({
      sessionKey,
      ...indexed,
      scratchpad: scratchpad.slice(0, MAX_SCRATCHPAD_LENGTH),
      editTarget: null,
    });
  },

  addAnnotations: (inputs) => {
    const state = get();
    const currentCount = state.orderedIds.length;
    if (currentCount >= MAX_ANNOTATIONS_PER_SESSION) {
      return { createdIds: [], limitReached: true };
    }
    const now = Date.now();
    const sharedGroupId = inputs.length > 1 ? inputs[0]?.groupId || makeId() : inputs[0]?.groupId;
    const created: ExamAnnotation[] = [];

    for (const raw of inputs) {
      if (currentCount + created.length >= MAX_ANNOTATIONS_PER_SESSION) break;
      if (raw.start >= raw.end) continue;
      created.push({
        id: raw.id || makeId(),
        groupId: sharedGroupId,
        scopeId: raw.scopeId,
        scopeLabel: raw.scopeLabel,
        start: raw.start,
        end: raw.end,
        color: raw.color,
        quote: raw.quote,
        note: raw.note ? raw.note.slice(0, MAX_NOTE_LENGTH) : undefined,
        createdAt: raw.createdAt ?? now,
      });
    }

    if (created.length === 0) {
      return { createdIds: [], limitReached: false };
    }

    const nextById = { ...state.annotationsById };
    const nextByScope = { ...state.byScope };
    const nextOrdered = [...state.orderedIds];

    for (const item of created) {
      nextById[item.id] = item;
      nextOrdered.push(item.id);
      nextByScope[item.scopeId] = [...(nextByScope[item.scopeId] || []), item];
    }

    const allItems = nextOrdered.map((id) => nextById[id]);
    writePersistedSession(state.sessionKey, allItems, state.scratchpad);

    set({
      annotationsById: nextById,
      byScope: nextByScope,
      orderedIds: nextOrdered,
    });

    return {
      createdIds: created.map((c) => c.id),
      limitReached: nextOrdered.length >= MAX_ANNOTATIONS_PER_SESSION,
    };
  },

  updateAnnotation: (id, patch) => {
    const state = get();
    const target = state.annotationsById[id];
    if (!target) return;

    const cleanNote =
      patch.note !== undefined ? patch.note.slice(0, MAX_NOTE_LENGTH).trim() : undefined;
    const siblingIds = target.groupId
      ? state.orderedIds.filter((oid) => state.annotationsById[oid]?.groupId === target.groupId)
      : [id];

    const nextById = { ...state.annotationsById };
    const touchedScopes = new Set<string>();

    for (const sid of siblingIds) {
      const prevItem = nextById[sid];
      if (!prevItem) continue;
      nextById[sid] = {
        ...prevItem,
        color: patch.color ?? prevItem.color,
        note: patch.note !== undefined ? cleanNote || undefined : prevItem.note,
      };
      touchedScopes.add(prevItem.scopeId);
    }

    const nextByScope = { ...state.byScope };
    for (const scopeId of touchedScopes) {
      nextByScope[scopeId] = (nextByScope[scopeId] || []).map((item) => nextById[item.id] || item);
    }

    const allItems = state.orderedIds.map((oid) => nextById[oid]);
    writePersistedSession(state.sessionKey, allItems, state.scratchpad);

    set({
      annotationsById: nextById,
      byScope: nextByScope,
    });
  },

  removeAnnotation: (id) => {
    const state = get();
    const target = state.annotationsById[id];
    if (!target) return;

    const removeIds = new Set(
      target.groupId
        ? state.orderedIds.filter((oid) => state.annotationsById[oid]?.groupId === target.groupId)
        : [id]
    );

    const nextById = { ...state.annotationsById };
    const touchedScopes = new Set<string>();
    for (const rid of removeIds) {
      const item = nextById[rid];
      if (item) {
        touchedScopes.add(item.scopeId);
        delete nextById[rid];
      }
    }

    const nextOrdered = state.orderedIds.filter((oid) => !removeIds.has(oid));
    const nextByScope = { ...state.byScope };
    for (const scopeId of touchedScopes) {
      const remaining = (nextByScope[scopeId] || []).filter((item) => !removeIds.has(item.id));
      if (remaining.length > 0) nextByScope[scopeId] = remaining;
      else delete nextByScope[scopeId];
    }

    const allItems = nextOrdered.map((oid) => nextById[oid]);
    writePersistedSession(state.sessionKey, allItems, state.scratchpad);

    set({
      annotationsById: nextById,
      byScope: nextByScope,
      orderedIds: nextOrdered,
      editTarget:
        state.editTarget && removeIds.has(state.editTarget.annotationId) ? null : state.editTarget,
    });
  },

  clearAllHighlights: () => {
    const state = get();
    writePersistedSession(state.sessionKey, [], state.scratchpad);
    set({
      annotationsById: {},
      byScope: {},
      orderedIds: [],
      editTarget: null,
    });
  },

  setScratchpad: (text) => {
    const nextText = text.slice(0, MAX_SCRATCHPAD_LENGTH);
    const state = get();
    const allItems = state.orderedIds.map((oid) => state.annotationsById[oid]);
    writePersistedSession(state.sessionKey, allItems, nextText);
    set({ scratchpad: nextText });
  },

  openEditTarget: (target) => set({ editTarget: target }),
  closeEditTarget: () => set({ editTarget: null }),
}));
