"use client";

import { useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { GuideRole } from "@/types/site-guide";

export const SITE_GUIDE_CONFIG_QUERY_KEY = ["site-guide-public-config"] as const;
const SITE_GUIDE_BROADCAST_CHANNEL = "moonlab-site-guide-config";
const SITE_GUIDE_STORAGE_SYNC_KEY = "moonlab:site-guide-config:updated_at";

export function notifySiteGuideConfigChanged(): void {
  if (typeof window === "undefined") return;
  const ts = Date.now();
  try {
    if (typeof BroadcastChannel !== "undefined") {
      const bc = new BroadcastChannel(SITE_GUIDE_BROADCAST_CHANNEL);
      bc.postMessage({ type: "updated", ts });
      bc.close();
    }
  } catch {}
  try {
    window.localStorage.setItem(SITE_GUIDE_STORAGE_SYNC_KEY, String(ts));
  } catch {}
}

export interface SiteGuidePublicConfig {
  enabled: boolean;
  enabled_roles: GuideRole[];
  bot_name: string;
  badge_label: string;
  mascot_id: string;
  mascot_url: string;
  mascot_animation_enabled: boolean;
  mascot_speed: number;
  welcome_message: string;
  quick_prompts_student: string[];
}

export const DEFAULT_SITE_GUIDE_PUBLIC_CONFIG: SiteGuidePublicConfig = {
  enabled: true,
  enabled_roles: ["student", "expert", "admin"],
  bot_name: "MoonGuide AI",
  badge_label: "Hướng dẫn",
  mascot_id: "preset:scifi_ai",
  mascot_url: "/animations/site-guide-scifi-ai.json",
  mascot_animation_enabled: true,
  mascot_speed: 0.85,
  welcome_message:
    "Chào bạn! Mình là MoonGuide AI — trợ lý thông thái đồng hành toàn trang MoonLab. Chọn câu hỏi mẫu hoặc nhập điều bạn muốn hỏi nhé!",
  quick_prompts_student: [
    "Điểm Overall IELTS trên MoonLab được tính và làm tròn ra sao?",
    "Khác nhau giữa chế độ Practice và Mock Exam là gì?",
    "Tôi mới vào thì nên làm gì đầu tiên?",
    "Làm sao xem giải thích câu sai và nhờ Chuyên gia chấm Writing?",
  ],
};

export function useSiteGuideConfig() {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (typeof window === "undefined") return;
    const triggerRefresh = () => {
      void queryClient.invalidateQueries({ queryKey: SITE_GUIDE_CONFIG_QUERY_KEY });
    };

    let bc: BroadcastChannel | null = null;
    try {
      if (typeof BroadcastChannel !== "undefined") {
        bc = new BroadcastChannel(SITE_GUIDE_BROADCAST_CHANNEL);
        bc.onmessage = triggerRefresh;
      }
    } catch {}

    const onStorage = (e: StorageEvent) => {
      if (e.key === SITE_GUIDE_STORAGE_SYNC_KEY) triggerRefresh();
    };
    window.addEventListener("storage", onStorage);

    return () => {
      window.removeEventListener("storage", onStorage);
      try {
        bc?.close();
      } catch {}
    };
  }, [queryClient]);

  const query = useQuery<SiteGuidePublicConfig>({
    queryKey: SITE_GUIDE_CONFIG_QUERY_KEY,
    queryFn: async () => {
      try {
        const res = await apiClient.get<{ data: SiteGuidePublicConfig }>("/api/v1/guide/config", {
          headers: { "Cache-Control": "no-cache" },
        });
        return { ...DEFAULT_SITE_GUIDE_PUBLIC_CONFIG, ...(res.data?.data || {}) };
      } catch {
        return DEFAULT_SITE_GUIDE_PUBLIC_CONFIG;
      }
    },
    staleTime: 30 * 1000,
    refetchOnMount: "always",
    refetchOnWindowFocus: true,
    refetchOnReconnect: true,
    retry: 0,
    placeholderData: DEFAULT_SITE_GUIDE_PUBLIC_CONFIG,
  });

  return {
    config: query.data ?? DEFAULT_SITE_GUIDE_PUBLIC_CONFIG,
    refetch: query.refetch,
  };
}
