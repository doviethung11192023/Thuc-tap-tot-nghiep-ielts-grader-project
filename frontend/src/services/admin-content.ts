import apiClient from "@/lib/api-client";
import type { 
  TestItem, TestSet, BandConversion, SystemSetting, IngestResponse,
  DatasetScanResult, ScannedTestItem, SkillType, ContentStatus, AllowedMode, TestDifficulty 
} from "@/types/exam";

export interface ListTestsParams {
  page?: number;
  limit?: number;
  skill?: SkillType;
  status?: ContentStatus;
  allowed_mode?: AllowedMode;
  test_set_id?: string;
  difficulty?: string;
  is_placement?: boolean;
  sort_by?: string;
  search?: string;
  test_format?: "full" | "exercise";
}

export async function getTests(params?: ListTestsParams) {
  const res = await apiClient.get<{ meta: { code: number }; data: { items: TestItem[]; total: number } }>(
    "/api/v1/admin/tests",
    { params }
  );
  return res.data.data;
}

export async function getTestDetail(testId: string) {
  const res = await apiClient.get<{ meta: { code: number }; data: TestItem }>(
    `/api/v1/admin/tests/${testId}`
  );
  return res.data.data;
}

export async function createTest(payload: {
  title: string;
  skill: SkillType;
  test_set_id?: string | null;
  allowed_mode?: AllowedMode;
  status?: ContentStatus;
  duration_min?: number;
  difficulty?: TestDifficulty;
  origin?: string;
  source_name?: string;
}) {
  const res = await apiClient.post("/api/v1/admin/tests", payload);
  return res.data.data;
}


export async function updateTest(testId: string, payload: Partial<TestItem>) {
  const res = await apiClient.put(`/api/v1/admin/tests/${testId}`, payload);
  return res.data.data;
}

export async function updateTestStatus(testId: string, status: ContentStatus) {
  const res = await apiClient.patch(`/api/v1/admin/tests/${testId}/status`, { status });
  return res.data.data;
}

export async function bulkUpdateTestStatus(testIds: string[], status: ContentStatus) {
  const res = await apiClient.post("/api/v1/admin/tests/bulk-status", { test_ids: testIds, status });
  return res.data;
}

export interface DifficultySuggestionItem {
  id: string;
  title: string;
  skill: SkillType;
  allowed_mode: AllowedMode;
  is_placement: boolean;
  current_difficulty: TestDifficulty;
  suggested_difficulty: TestDifficulty;
  needs_change: boolean;
  signal_source: "rasch_irt" | "attempt_band_empirical" | "insufficient_data";
  avg_rasch_b: number | null;
  avg_attempt_band: number | null;
  calibrated_questions: number;
  sample_size: number;
}

export interface DifficultySuggestionsResponse {
  summary: {
    total_published: number;
    easy_count: number;
    medium_count: number;
    hard_count: number;
    needs_change_count: number;
  };
  items: DifficultySuggestionItem[];
}

export async function updateTestMetadata(
  testId: string,
  payload: { difficulty?: TestDifficulty; is_placement?: boolean }
): Promise<TestItem> {
  const res = await apiClient.patch<{ meta: { code: number }; data: TestItem }>(
    `/api/v1/admin/tests/${testId}/metadata`,
    payload
  );
  return res.data.data;
}

export async function getDifficultySuggestions(): Promise<DifficultySuggestionsResponse> {
  const res = await apiClient.get<{ meta: { code: number }; data: DifficultySuggestionsResponse }>(
    "/api/v1/admin/tests/difficulty-suggestions"
  );
  return res.data.data;
}

export async function applyDifficultySuggestions(
  updates: Array<{ test_id: string; difficulty: TestDifficulty }>
): Promise<{ updated_count: number }> {
  const res = await apiClient.post<{ meta: { code: number }; data: { updated_count: number } }>(
    "/api/v1/admin/tests/difficulty-apply",
    { updates }
  );
  return res.data.data;
}

export async function cloneTestToDraft(testId: string): Promise<TestItem> {
  const res = await apiClient.post<{ meta: { code: number }; data: TestItem }>(
    `/api/v1/admin/tests/${testId}/clone-draft`
  );
  return res.data.data;
}

export async function deleteTest(testId: string) {
  await apiClient.delete(`/api/v1/admin/tests/${testId}`);
}

export async function getTestSets(): Promise<TestSet[]> {
  try {
    const res = await apiClient.get<any>("/api/v1/admin/test-sets");
    const d = res.data?.data;
    if (Array.isArray(d)) return d;
    if (d && Array.isArray(d.items)) return d.items;
  } catch {}
  return [];
}

export async function createTestSet(name: string): Promise<TestSet> {
  const res = await apiClient.post("/api/v1/admin/test-sets", { name });
  return res.data.data;
}

export async function createSection(testId: string, payload: any) {
  const res = await apiClient.post(`/api/v1/admin/tests/${testId}/sections`, payload);
  return res.data.data;
}

export async function updateSection(sectionId: string, payload: any) {
  const res = await apiClient.put(`/api/v1/admin/sections/${sectionId}`, payload);
  return res.data.data;
}

export async function deleteSection(sectionId: string) {
  await apiClient.delete(`/api/v1/admin/sections/${sectionId}`);
}

export async function createQuestionGroup(sectionId: string, payload: any) {
  const res = await apiClient.post(`/api/v1/admin/sections/${sectionId}/question-groups`, payload);
  return res.data.data;
}

export async function deleteQuestionGroup(groupId: string) {
  await apiClient.delete(`/api/v1/admin/question-groups/${groupId}`);
}

export async function createQuestion(groupId: string, payload: any) {
  const res = await apiClient.post(`/api/v1/admin/question-groups/${groupId}/questions`, payload);
  return res.data.data;
}

export async function updateQuestion(questionId: string, payload: any) {
  const res = await apiClient.put(`/api/v1/admin/questions/${questionId}`, payload);
  return res.data.data;
}

export async function deleteQuestion(questionId: string) {
  await apiClient.delete(`/api/v1/admin/questions/${questionId}`);
}

export async function uploadMedia(file: File, folder: string = "general") {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("folder", folder);
  const res = await apiClient.post("/api/v1/admin/media/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" }
  });
  return res.data.data;
}

export async function getBandConversions(skill?: string): Promise<BandConversion[]> {
  const res = await apiClient.get<{ meta: { code: number }; data: BandConversion[] }>(
    "/api/v1/admin/core/band-conversions",
    { params: { skill } }
  );
  return res.data.data;
}

export async function updateBandConversion(id: string, payload: Partial<BandConversion>) {
  const res = await apiClient.put(`/api/v1/admin/core/band-conversions/${id}`, payload);
  return res.data.data;
}

export async function getSystemSettings(): Promise<SystemSetting[]> {
  const res = await apiClient.get<{ meta: { code: number }; data: SystemSetting[] }>(
    "/api/v1/admin/core/settings"
  );
  return res.data.data;
}

export async function updateSystemSetting(key: string, value: Record<string, unknown>, description?: string) {
  const res = await apiClient.put(`/api/v1/admin/core/settings/${key}`, { value, description });
  return res.data.data;
}

export async function scanDataset(dataset_path?: string): Promise<DatasetScanResult> {
  const res = await apiClient.get<DatasetScanResult>("/api/v1/admin/ingest/scan", {
    params: { dataset_path }
  });
  return res.data;
}

export async function ingestCrawledDataset(payload?: {
  dataset_path?: string;
  default_difficulty?: string;
  test_limit?: number;
  include_reading_listening?: boolean;
  include_writing?: boolean;
  include_speaking?: boolean;
  only_pending?: boolean;
  selected_tests?: ScannedTestItem[];
}): Promise<IngestResponse> {
  const res = await apiClient.post<IngestResponse>("/api/v1/admin/ingest/crawled-test", payload || {});
  return res.data;
}
