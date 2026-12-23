"use client";

import { useState, useEffect, useCallback } from "react";
import { getAccountEpoch, onAccountChange } from "@/lib/account-scoped-cache";
import {
  getLearningProfileOverview,
  getLearningProfileTestPractice,
  updateLearningProfileGoals,
} from "@/services/learning-profile";
import { invalidateLearnerNextStepCache, prefetchLearnerNextStep } from "@/hooks/useLearnerNextStep";
import type {
  LearningProfileOverviewData,
  LearningProfileTestPracticeData,
  GoalUpdatePayload,
} from "@/types/learning-profile";

const PROFILE_CACHE_TTL_MS = 60_000;

let cachedOverview: LearningProfileOverviewData | null = null;
let cachedPractice: LearningProfileTestPracticeData | null = null;
let cachedAt = 0;
let inFlightPromise: Promise<{
  overview: LearningProfileOverviewData;
  practice: LearningProfileTestPracticeData;
}> | null = null;

// Nhiều nơi cùng hiện hồ sơ (trang hồ sơ, màn chào): nơi này tải lại thì nơi kia cũng đổi theo
const profileListeners = new Set<() => void>();

// Người đăng nhập sau không được thấy (hay bị xét theo) hồ sơ của người trước
onAccountChange(() => {
  cachedOverview = null;
  cachedPractice = null;
  cachedAt = 0;
  inFlightPromise = null;
});

function isFreshCache(): boolean {
  return Boolean(cachedOverview && cachedPractice && Date.now() - cachedAt < PROFILE_CACHE_TTL_MS);
}

export function invalidateLearningProfileCache(): void {
  cachedOverview = null;
  cachedPractice = null;
  cachedAt = 0;
  inFlightPromise = null;
  invalidateLearnerNextStepCache();
}

function fetchSharedProfileData(forceRefresh = false) {
  if (!forceRefresh && isFreshCache()) {
    return Promise.resolve({
      overview: cachedOverview!,
      practice: cachedPractice!,
    });
  }
  if (!forceRefresh && inFlightPromise) {
    return inFlightPromise;
  }

  const epoch = getAccountEpoch();
  const req = Promise.all([
    getLearningProfileOverview(),
    getLearningProfileTestPractice(),
  ])
    .then(([ovData, prData]) => {
      if (epoch === getAccountEpoch()) {
        cachedOverview = ovData;
        cachedPractice = prData;
        cachedAt = Date.now();
        profileListeners.forEach((notify) => notify());
      }
      return { overview: ovData, practice: prData };
    })
    .finally(() => {
      if (inFlightPromise === req) {
        inFlightPromise = null;
      }
    });

  inFlightPromise = req;
  return req;
}

export function useLearningProfile() {
  const [overview, setOverview] = useState<LearningProfileOverviewData | null>(() => cachedOverview);
  const [practice, setPractice] = useState<LearningProfileTestPracticeData | null>(() => cachedPractice);
  const [loading, setLoading] = useState<boolean>(() => !cachedOverview);
  const [savingGoal, setSavingGoal] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchProfileData = useCallback(async (forceRefresh = false) => {
    if (forceRefresh) {
      invalidateLearningProfileCache();
      setLoading(true);
    } else if (isFreshCache()) {
      setOverview(cachedOverview);
      setPractice(cachedPractice);
      setLoading(false);
      return;
    }
    if (!cachedOverview) setLoading(true);
    setError(null);
    try {
      const { overview: ovData, practice: prData } = await fetchSharedProfileData(forceRefresh);
      setOverview(ovData);
      setPractice(prData);
    } catch (err: any) {
      console.warn("Lỗi tải Learning Profile:", err);
      const fallbackMsg =
        "Không thể làm mới dữ liệu do lỗi kết nối hoặc máy chủ. Số liệu bên dưới có thể chưa phải mới nhất.";
      setError(!err?.response ? fallbackMsg : err?.response?.data?.detail || fallbackMsg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const syncFromCache = () => {
      setOverview(cachedOverview);
      setPractice(cachedPractice);
    };
    profileListeners.add(syncFromCache);
    return () => {
      profileListeners.delete(syncFromCache);
    };
  }, []);

  useEffect(() => {
    if (isFreshCache()) {
      setOverview(cachedOverview);
      setPractice(cachedPractice);
      setLoading(false);
      return;
    }
    prefetchLearnerNextStep();
    void fetchProfileData(false);
  }, [fetchProfileData]);

  const saveGoals = async (payload: GoalUpdatePayload) => {
    setSavingGoal(true);
    try {
      await updateLearningProfileGoals(payload);
      await fetchProfileData(true);
      return true;
    } catch (err: any) {
      alert("Lỗi khi lưu mục tiêu: " + (err?.response?.data?.detail || err.message));
      return false;
    } finally {
      setSavingGoal(false);
    }
  };

  return {
    overview,
    practice,
    loading,
    savingGoal,
    error,
    refresh: () => fetchProfileData(true),
    saveGoals,
  };
}
