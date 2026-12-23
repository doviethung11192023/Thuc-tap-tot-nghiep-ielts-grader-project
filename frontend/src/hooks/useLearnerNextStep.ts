"use client";

import { useEffect, useState } from "react";
import { getAccountEpoch, onAccountChange } from "@/lib/account-scoped-cache";
import { getLearnerNextStep } from "@/services/learning-profile";
import type { LearnerNextStep } from "@/types/learning-profile";

// Gọi sẵn khi Learning Profile vừa mở, song song với overview; giữ promise in-flight cho tới khi xong
// để React StrictMode / lần mount đầu không bắn 2 request trùng nhau, và cache ngắn theo refreshKey (SWR)
// để chuyển tab Overview <-> Test Practice hoặc quay lại trang hiện ngay (0ms).
const PREFETCH_MAX_AGE_MS = 15_000;
const SWR_FRESH_MS = 30_000;

let inflightRequest: { at: number; promise: Promise<LearnerNextStep> } | null = null;
let lastPrefetched: { at: number; data: LearnerNextStep } | null = null;
let cachedNextStep: { key: string; data: LearnerNextStep; at: number } | null = null;

// Thẻ đang hiện tự tải lại khi cache bị xoá (bấm "Làm mới", đổi mục tiêu), không cần dựng lại cả trang
const invalidateListeners = new Set<() => void>();

export function invalidateLearnerNextStepCache(): void {
  inflightRequest = null;
  lastPrefetched = null;
  cachedNextStep = null;
  invalidateListeners.forEach((notify) => notify());
}

// Đổi tài khoản: chỉ xoá, không báo thẻ đang hiện tải lại (lúc đăng xuất không còn phiên để gọi API)
onAccountChange(() => {
  inflightRequest = null;
  lastPrefetched = null;
  cachedNextStep = null;
});

function fetchSharedNextStep(): Promise<LearnerNextStep> {
  if (inflightRequest && Date.now() - inflightRequest.at < PREFETCH_MAX_AGE_MS) {
    return inflightRequest.promise;
  }
  const epoch = getAccountEpoch();
  const promise = getLearnerNextStep()
    .then((data) => {
      if (epoch === getAccountEpoch()) lastPrefetched = { at: Date.now(), data };
      return data;
    })
    .finally(() => {
      if (inflightRequest?.promise === promise) {
        inflightRequest = null;
      }
    });
  inflightRequest = { at: Date.now(), promise };
  return promise;
}

export function prefetchLearnerNextStep(): void {
  if (cachedNextStep && Date.now() - cachedNextStep.at < PREFETCH_MAX_AGE_MS) {
    return;
  }
  fetchSharedNextStep().catch(() => {}); // lỗi được xử lý khi hook dùng tới promise này
}

interface NextStepState {
  key: string | null;
  data: LearnerNextStep | null;
  error: string | null;
}

function initialNextStepState(refreshKey: string): NextStepState {
  if (cachedNextStep) {
    return { key: cachedNextStep.key, data: cachedNextStep.data, error: null };
  }
  if (lastPrefetched && Date.now() - lastPrefetched.at < PREFETCH_MAX_AGE_MS) {
    return { key: refreshKey, data: lastPrefetched.data, error: null };
  }
  return { key: null, data: null, error: null };
}

/**
 * Thẻ "Bước tiếp theo" (spec 005). Tải lại khi `refreshKey` đổi (user, mục tiêu, ngày thi hoặc số bài làm đổi).
 * Giữ dữ liệu cũ lúc revalidate (SWR) để tránh nháy khung và dedupe mọi request trùng nhau.
 */
export function useLearnerNextStep(refreshKey: string) {
  const [state, setState] = useState<NextStepState>(() => initialNextStepState(refreshKey));
  const [reloadCount, setReloadCount] = useState(0);

  useEffect(() => {
    const reload = () => setReloadCount((n) => n + 1);
    invalidateListeners.add(reload);
    return () => {
      invalidateListeners.delete(reload);
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    const now = Date.now();
    const epoch = getAccountEpoch();
    let req: Promise<LearnerNextStep>;

    if (cachedNextStep && cachedNextStep.key === refreshKey && now - cachedNextStep.at < SWR_FRESH_MS) {
      req = Promise.resolve(cachedNextStep.data);
    } else if (lastPrefetched && now - lastPrefetched.at < PREFETCH_MAX_AGE_MS) {
      const data = lastPrefetched.data;
      lastPrefetched = null;
      cachedNextStep = { key: refreshKey, data, at: now };
      req = Promise.resolve(data);
    } else {
      req = fetchSharedNextStep().then((data) => {
        if (epoch === getAccountEpoch()) {
          lastPrefetched = null;
          cachedNextStep = { key: refreshKey, data, at: Date.now() };
        }
        return data;
      });
    }

    req
      .then((data) => {
        if (!cancelled) setState({ key: refreshKey, data, error: null });
      })
      .catch(() => {
        if (!cancelled) setState((s) => ({ ...s, key: refreshKey, error: "Không tải được gợi ý bước tiếp theo" }));
      });
    return () => {
      cancelled = true;
    };
  }, [refreshKey, reloadCount]);

  return { nextStep: state.data, loading: state.key !== refreshKey, error: state.error };
}
