"use client";

import { useState, useEffect, useCallback } from "react";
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

let cachedOverview: LearningProfileOverviewData | null = null;
let cachedPractice: LearningProfileTestPracticeData | null = null;

export function invalidateLearningProfileCache(): void {
  cachedOverview = null;
  cachedPractice = null;
  invalidateLearnerNextStepCache();
}

export function useLearningProfile() {
  const [overview, setOverview] = useState<LearningProfileOverviewData | null>(() => cachedOverview);
  const [practice, setPractice] = useState<LearningProfileTestPracticeData | null>(() => cachedPractice);
  const [loading, setLoading] = useState<boolean>(() => !cachedOverview);
  const [savingGoal, setSavingGoal] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchProfileData = useCallback(async (forceRefresh = false) => {
    if (forceRefresh) {
      cachedOverview = null;
      cachedPractice = null;
      invalidateLearnerNextStepCache();
    }
    if (!cachedOverview) setLoading(true);
    setError(null);
    try {
      const ovPromise = getLearningProfileOverview().then((ovData) => {
        cachedOverview = ovData;
        setOverview(ovData);
        setLoading(false);
        return ovData;
      });

      const prPromise = getLearningProfileTestPractice().then((prData) => {
        cachedPractice = prData;
        setPractice(prData);
        return prData;
      });

      await Promise.all([ovPromise, prPromise]);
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
    prefetchLearnerNextStep();
    fetchProfileData();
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
