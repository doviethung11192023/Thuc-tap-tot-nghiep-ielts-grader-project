import apiClient from "@/lib/api-client";
import type {
  LearningProfileOverviewData,
  LearningProfileTestPracticeData,
  GoalUpdatePayload,
  StreakSummaryData,
  StudyPlanUpdatePayload,
  LearnerNextStep,
  PlacementStatusData,
  PlacementSessionStart,
  PlacementSubmitResult,
  EquippedBadgeSummary,
  ResearchConsentStatus,
  ResearchConsentActionPayload,
} from "@/types/learning-profile";

export async function getLearningProfileOverview(): Promise<LearningProfileOverviewData> {
  const res = await apiClient.get<{ meta: { code: number }; data: LearningProfileOverviewData }>(
    "/api/v1/test-practice/learning-profile"
  );
  return res.data.data;
}

export async function getLearningProfileTestPractice(): Promise<LearningProfileTestPracticeData> {
  const res = await apiClient.get<{ meta: { code: number }; data: LearningProfileTestPracticeData }>(
    "/api/v1/test-practice/learning-profile/test-practice"
  );
  return res.data.data;
}

/** Thẻ "Bước tiếp theo": tính lại mỗi lần xem (spec 005) */
export async function getLearnerNextStep(): Promise<LearnerNextStep> {
  const res = await apiClient.get<{ meta: { code: number }; data: LearnerNextStep }>(
    "/api/v1/test-practice/learning-profile/next-step"
  );
  return res.data.data;
}

export async function updateLearningProfileGoals(payload: GoalUpdatePayload): Promise<unknown> {
  const res = await apiClient.put<{ meta: { code: number }; data: unknown }>(
    "/api/v1/test-practice/learning-profile/goals",
    payload
  );
  return res.data.data;
}

export async function getStreakSummary(): Promise<StreakSummaryData> {
  const res = await apiClient.get<{ meta: { code: number }; data: StreakSummaryData }>(
    "/api/v1/test-practice/learning-profile/streak-summary"
  );
  return res.data.data;
}

export async function updateStudyPlan(payload: StudyPlanUpdatePayload): Promise<unknown> {
  const res = await apiClient.put<{ meta: { code: number }; data: unknown }>(
    "/api/v1/test-practice/learning-profile/study-plan",
    payload
  );
  return res.data.data;
}

export async function claimStreakRepair(): Promise<{
  restored: boolean;
  current_streak: number;
  longest_streak: number;
}> {
  const res = await apiClient.post<{
    meta: { code: number };
    data: { restored: boolean; current_streak: number; longest_streak: number };
  }>("/api/v1/test-practice/learning-profile/streak/repair", {});
  return res.data.data;
}

export async function getPlacementStatus(): Promise<PlacementStatusData> {
  const res = await apiClient.get<{ meta: { code: number }; data: PlacementStatusData }>(
    "/api/v1/test-practice/placement/status"
  );
  return res.data.data;
}

export async function startPlacementSession(): Promise<PlacementSessionStart> {
  const res = await apiClient.post<{ meta: { code: number }; data: PlacementSessionStart }>(
    "/api/v1/test-practice/placement/start",
    {}
  );
  return res.data.data;
}

export async function submitPlacementSession(
  sessionId: string,
  payload: {
    listening_answers: Record<string, string | string[]>;
    reading_answers: Record<string, string | string[]>;
    time_spent_sec?: number;
  }
): Promise<PlacementSubmitResult> {
  const res = await apiClient.post<{ meta: { code: number }; data: PlacementSubmitResult }>(
    `/api/v1/test-practice/placement/${sessionId}/submit`,
    payload
  );
  return res.data.data;
}

export async function updateEquippedBadge(
  badgeId: string | null
): Promise<{ equipped_badge_id: string; equipped_badge: EquippedBadgeSummary | null; message?: string }> {
  const res = await apiClient.put<{
    meta: { code: number; message?: string };
    data: { equipped_badge_id: string; equipped_badge: EquippedBadgeSummary | null };
  }>("/api/v1/test-practice/learning-profile/equipped-badge", { badge_id: badgeId });
  return { ...res.data.data, message: res.data.meta?.message };
}

export async function getResearchConsent(): Promise<ResearchConsentStatus> {
  const res = await apiClient.get<{ meta: { code: number }; data: ResearchConsentStatus }>(
    "/api/v1/test-practice/learning-profile/research-consent"
  );
  return res.data.data;
}

export async function updateResearchConsent(
  payload: ResearchConsentActionPayload
): Promise<ResearchConsentStatus> {
  const res = await apiClient.post<{ meta: { code: number }; data: ResearchConsentStatus }>(
    "/api/v1/test-practice/learning-profile/research-consent",
    payload
  );
  return res.data.data;
}
