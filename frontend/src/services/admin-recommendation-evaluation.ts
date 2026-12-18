import apiClient from "@/lib/api-client";
import type {
  FunnelEngineFilter,
  RecEvalExperimentsData,
  RecEvalFunnelData,
  RecEvalOverviewData,
  RecEvalPersonalizationData,
  WindowDays,
} from "@/types/admin-recommendation-evaluation";

const BASE = "/api/v1/admin/recommendation-evaluation";

export async function getRecEvalOverview(days: WindowDays): Promise<RecEvalOverviewData> {
  const res = await apiClient.get<{ data: RecEvalOverviewData }>(`${BASE}/overview`, { params: { days } });
  return res.data.data;
}

export async function getRecEvalFunnel(days: WindowDays, engine: FunnelEngineFilter): Promise<RecEvalFunnelData> {
  const res = await apiClient.get<{ data: RecEvalFunnelData }>(`${BASE}/funnel`, { params: { days, engine } });
  return res.data.data;
}

export async function getRecEvalExperiments(days: WindowDays): Promise<RecEvalExperimentsData> {
  const res = await apiClient.get<{ data: RecEvalExperimentsData }>(`${BASE}/experiments`, { params: { days } });
  return res.data.data;
}

export async function getRecEvalPersonalization(days: WindowDays): Promise<RecEvalPersonalizationData> {
  const res = await apiClient.get<{ data: RecEvalPersonalizationData }>(`${BASE}/personalization`, { params: { days } });
  return res.data.data;
}

export async function updateRecEvalSetting(key: "recommendation_tracking" | "experiment_config", value: Record<string, unknown>) {
  const res = await apiClient.put(`/api/v1/admin/core/settings/${key}`, { value });
  return res.data.data;
}
