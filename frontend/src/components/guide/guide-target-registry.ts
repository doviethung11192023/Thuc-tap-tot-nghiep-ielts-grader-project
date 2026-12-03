import type { GuideRole, GuideTargetSpec } from "@/types/site-guide";

export const ROLE_HOME_ROUTE: Record<GuideRole, string> = {
  student: "/learning-profile",
  expert: "/expert/assignments",
  admin: "/admin/statistics",
};

export const ROUTE_ALLOWLIST: Record<GuideRole, string[]> = {
  student: [
    "/learning-profile",
    "/learning-profile/placement",
    "/test-practice",
    "/test-practice/history",
    "/dashboard",
    "/history",
    "/profile",
  ],
  expert: [
    "/expert/assignments",
    "/expert/profile",
  ],
  admin: [
    "/admin/statistics",
    "/admin/tests",
    "/admin/reviews",
    "/admin/users",
    "/admin/ai-services",
    "/admin/ai-services/keys",
    "/admin/ai-services/models",
    "/admin/ai-services/prompts",
    "/admin/ai-services/runs",
    "/admin/ai-services/usage",
    "/admin/ai-gap",
    "/admin/audit-logs",
    "/admin/logs",
    "/admin/settings",
  ],
};

export const GUIDE_TARGET_REGISTRY: Record<string, GuideTargetSpec> = {
  "lp-banner": {
    id: "lp-banner",
    selector: "[data-tour='lp-banner']",
    route: "/learning-profile",
    tab: "overview",
    allowedRoles: ["student"],
    fallbackCardId: "card-goal-engine",
    label: "Hồ sơ & Mục tiêu Band",
  },
  "lp-streak": {
    id: "lp-streak",
    selector: "[data-tour='lp-streak']",
    route: "/learning-profile",
    tab: "overview",
    allowedRoles: ["student"],
    fallbackCardId: "card-streak-xp",
    label: "Chuỗi Streak & Điểm XP",
  },
  "lp-next-step": {
    id: "lp-next-step",
    selector: "[data-tour='lp-next-step']",
    route: "/learning-profile",
    tab: "overview",
    allowedRoles: ["student"],
    fallbackCardId: "card-placement-test",
    label: "Đề xuất bước tiếp theo",
  },
  "lp-bands-radar": {
    id: "lp-bands-radar",
    selector: "[data-tour='lp-bands-radar']",
    route: "/learning-profile",
    tab: "overview",
    allowedRoles: ["student"],
    fallbackCardId: "card-band-formula",
    label: "Band 4 kỹ năng & Overall",
  },
  "lp-badges": {
    id: "lp-badges",
    selector: "[data-tour='lp-badges']",
    route: "/learning-profile",
    tab: "overview",
    allowedRoles: ["student"],
    fallbackCardId: "card-badges",
    label: "Bộ sưu tập Huy hiệu",
  },
  "tp-mock-launcher": {
    id: "tp-mock-launcher",
    selector: "[data-tour='tp-mock-launcher']",
    route: "/test-practice",
    tab: "explore",
    allowedRoles: ["student"],
    fallbackCardId: "card-practice-vs-mock",
    label: "Bộ đề Thi thử IELTS",
  },
  "tp-direct-tests": {
    id: "tp-direct-tests",
    selector: "[data-tour='tp-direct-tests']",
    route: "/test-practice",
    tab: "explore",
    allowedRoles: ["student"],
    fallbackCardId: "card-practice-vs-mock",
    label: "Kho đề Luyện tập 4 kỹ năng",
  },
  "tp-by-type-grid": {
    id: "tp-by-type-grid",
    selector: "[data-tour='tp-by-type-grid']",
    route: "/test-practice",
    tab: "by-type",
    allowedRoles: ["student"],
    fallbackCardId: "card-micro-drill",
    label: "Luyện chuyên sâu theo Dạng bài",
  },
  "tp-history-widget": {
    id: "tp-history-widget",
    selector: "[data-tour='tp-history-widget']",
    route: "/test-practice",
    tab: "explore",
    allowedRoles: ["student"],
    fallbackCardId: "card-review-sop",
    label: "Radar & Lịch sử bài làm",
  },
  "writing-lab-cta": {
    id: "writing-lab-cta",
    selector: "[data-tour='tp-direct-tests']",
    route: "/test-practice",
    tab: "explore",
    allowedRoles: ["student"],
    fallbackCardId: "card-writing-ai",
    label: "Phòng luyện Writing AI",
  },
  "expert-queue-list": {
    id: "expert-queue-list",
    selector: "[data-tour='expert-queue-list']",
    route: "/expert/assignments",
    allowedRoles: ["expert", "admin"],
    fallbackCardId: "card-expert-sla",
    label: "Hàng đợi bài chấm Chuyên gia",
  },
  "admin-kpi-overview": {
    id: "admin-kpi-overview",
    selector: "[data-tour='admin-kpi-overview']",
    route: "/admin/statistics",
    allowedRoles: ["admin"],
    fallbackCardId: "card-admin-telemetry",
    label: "Tổng quan vận hành hệ thống",
  },
  "admin-tutor-telemetry": {
    id: "admin-tutor-telemetry",
    selector: "[data-tour='admin-tutor-telemetry']",
    route: "/admin/settings",
    allowedRoles: ["admin"],
    fallbackCardId: "card-admin-telemetry",
    label: "Telemetry & FinOps MoonBot",
  },
};

export function isAllowedRouteForRole(route: string, role: GuideRole): boolean {
  const basePath = route.split("?")[0];
  return ROUTE_ALLOWLIST[role].includes(basePath);
}

export function resolveTargetForRole(targetId: string, role: GuideRole): GuideTargetSpec | null {
  const spec = GUIDE_TARGET_REGISTRY[targetId];
  if (!spec || !spec.allowedRoles.includes(role)) return null;
  if (!isAllowedRouteForRole(spec.route, role)) return null;
  return spec;
}
