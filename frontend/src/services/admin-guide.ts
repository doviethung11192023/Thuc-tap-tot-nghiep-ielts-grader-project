import apiClient from "@/lib/api-client";
import type { SiteGuidePublicConfig } from "@/hooks/useSiteGuideConfig";
import type { GuideRole } from "@/types/site-guide";

export interface AdminMascotItem {
  id: string;
  name: string;
  url: string;
  builtin: boolean;
  size_kb: number;
  fps: number;
  layers: number;
  created_at?: string;
}

export interface AdminGuideConfig {
  enabled: boolean;
  enabled_roles: GuideRole[];
  bot_name: string;
  badge_label: string;
  mascot_id: string;
  mascot_animation_enabled: boolean;
  mascot_speed: number;
  welcome_message: string;
  quick_prompts_student: string[];
  hourly_quota: number;
  max_response_words: number;
  custom_system_instructions: string;
}

export async function getAdminGuideConfig(): Promise<{
  config: AdminGuideConfig;
  defaults: AdminGuideConfig;
}> {
  const res = await apiClient.get<{ data: { config: AdminGuideConfig; defaults: AdminGuideConfig } }>(
    "/api/v1/admin/guide/config"
  );
  return res.data.data;
}

export async function saveAdminGuideConfig(config: AdminGuideConfig): Promise<SiteGuidePublicConfig> {
  const res = await apiClient.put<{ data: SiteGuidePublicConfig }>(
    "/api/v1/admin/guide/config",
    config
  );
  return res.data.data;
}

export async function listAdminMascots(): Promise<AdminMascotItem[]> {
  const res = await apiClient.get<{ data: { mascots: AdminMascotItem[] } }>("/api/v1/admin/mascots");
  return res.data.data.mascots;
}

export async function importAdminMascotFile(name: string, file: File): Promise<AdminMascotItem> {
  const form = new FormData();
  form.append("name", name);
  form.append("file", file);
  const res = await apiClient.post<{ data: { mascot: AdminMascotItem } }>(
    "/api/v1/admin/mascots/import",
    form,
    { headers: { "Content-Type": "multipart/form-data" } }
  );
  return res.data.data.mascot;
}

export async function importAdminMascotUrl(name: string, url: string): Promise<AdminMascotItem> {
  const form = new FormData();
  form.append("name", name);
  form.append("url", url);
  const res = await apiClient.post<{ data: { mascot: AdminMascotItem } }>(
    "/api/v1/admin/mascots/import",
    form,
    { headers: { "Content-Type": "multipart/form-data" } }
  );
  return res.data.data.mascot;
}

export async function deleteAdminMascot(mascotId: string): Promise<void> {
  await apiClient.delete(`/api/v1/admin/mascots/${mascotId}`);
}
