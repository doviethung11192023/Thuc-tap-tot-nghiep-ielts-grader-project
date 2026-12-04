"use client";

import { useCallback, useEffect, useState } from "react";

const FLAG_LRU_KEY = "exam-flags:lru:v1";
const MAX_STORED_ATTEMPTS = 15;

function readFlagsFromStorage(storageKey: string): Record<number, boolean> {
  if (typeof window === "undefined") return {};
  try {
    const raw = window.localStorage.getItem(storageKey);
    if (!raw) return {};
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    const out: Record<number, boolean> = {};
    for (const [k, v] of Object.entries(parsed)) {
      const n = Number(k);
      if (Number.isInteger(n) && n > 0 && v === true) {
        out[n] = true;
      }
    }
    return out;
  } catch {
    return {};
  }
}

function writeFlagsToStorage(storageKey: string, flags: Record<number, boolean>) {
  if (typeof window === "undefined") return;
  try {
    const compact: Record<string, boolean> = {};
    for (const [k, v] of Object.entries(flags)) {
      if (v) compact[k] = true;
    }
    if (Object.keys(compact).length === 0) {
      window.localStorage.removeItem(storageKey);
      return;
    }
    window.localStorage.setItem(storageKey, JSON.stringify(compact));

    const lruRaw = window.localStorage.getItem(FLAG_LRU_KEY);
    const lru = lruRaw ? (JSON.parse(lruRaw) as string[]) : [];
    const nextLru = [...lru.filter((k) => k !== storageKey), storageKey];
    while (nextLru.length > MAX_STORED_ATTEMPTS) {
      const evicted = nextLru.shift();
      if (evicted) window.localStorage.removeItem(evicted);
    }
    window.localStorage.setItem(FLAG_LRU_KEY, JSON.stringify(nextLru));
  } catch {
    // localStorage đầy hoặc bị chặn -> giữ state trong RAM
  }
}

export function useExamFlags(skill: "reading" | "listening", testId: string, attemptId?: string | null) {
  const storageKey = `exam-flags:${skill}:${attemptId || testId}`;
  const [flaggedQuestions, setFlaggedQuestions] = useState<Record<number, boolean>>(() =>
    readFlagsFromStorage(storageKey)
  );

  useEffect(() => {
    if (typeof window === "undefined") return;
    const raf = window.requestAnimationFrame(() => {
      const stored = readFlagsFromStorage(storageKey);
      setFlaggedQuestions((prev) => {
        if (Object.keys(stored).length > 0) return stored;
        return Object.keys(prev).length > 0 ? prev : {};
      });
    });
    return () => window.cancelAnimationFrame(raf);
  }, [storageKey]);

  const toggleFlag = useCallback(
    (qNum: number) => {
      setFlaggedQuestions((prev) => {
        const next = { ...prev, [qNum]: !prev[qNum] };
        if (!next[qNum]) delete next[qNum];
        writeFlagsToStorage(storageKey, next);
        return next;
      });
    },
    [storageKey]
  );

  const clearFlags = useCallback(() => {
    setFlaggedQuestions({});
    try {
      if (typeof window !== "undefined") {
        window.localStorage.removeItem(storageKey);
        if (testId) window.localStorage.removeItem(`exam-flags:${skill}:${testId}`);
      }
    } catch {}
  }, [storageKey, skill, testId]);

  return { flaggedQuestions, toggleFlag, clearFlags };
}
