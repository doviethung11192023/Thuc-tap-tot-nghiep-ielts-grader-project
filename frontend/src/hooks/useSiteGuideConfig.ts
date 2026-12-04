"use client";

import { useQuery } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { GuideRole } from "@/types/site-guide";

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
  const query = useQuery<SiteGuidePublicConfig>({
    queryKey: ["site-guide-public-config"],
    queryFn: async () => {
      try {
        const res = await apiClient.get<{ data: SiteGuidePublicConfig }>("/api/v1/guide/config");
        return { ...DEFAULT_SITE_GUIDE_PUBLIC_CONFIG, ...(res.data?.data || {}) };
      } catch {
        return DEFAULT_SITE_GUIDE_PUBLIC_CONFIG;
      }
    },
    staleTime: 5 * 60 * 1000,
    retry: 0,
    initialData: DEFAULT_SITE_GUIDE_PUBLIC_CONFIG,
  });

  return {
    config: query.data ?? DEFAULT_SITE_GUIDE_PUBLIC_CONFIG,
    refetch: query.refetch,
  };
}
