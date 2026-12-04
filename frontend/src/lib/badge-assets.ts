export type BadgeId =
  | "streak_bronze"
  | "streak_silver"
  | "streak_gold"
  | "mastery_bronze"
  | "mastery_silver"
  | "mastery_gold"
  | "breakthrough_bronze"
  | "breakthrough_silver"
  | "breakthrough_gold";

export interface BadgeAssetEntry {
  unlocked: string;
  locked: string;
  tier: "bronze" | "silver" | "gold";
  defaultTitle: string;
}

/**
 * Allowlist tĩnh cho 18 tài nguyên SVG (Phương án 1 - Option 1).
 * Mọi mã huy hiệu không nằm trong map này bị từ chối fail-closed để chặn path traversal.
 */
export const BADGE_ASSET_MAP: Record<BadgeId, BadgeAssetEntry> = {
  streak_bronze: {
    unlocked: "/badges/learner/streak_bronze.svg",
    locked: "/badges/learner/streak_bronze_locked.svg",
    tier: "bronze",
    defaultTitle: "Khởi động Bền bỉ",
  },
  streak_silver: {
    unlocked: "/badges/learner/streak_silver.svg",
    locked: "/badges/learner/streak_silver_locked.svg",
    tier: "silver",
    defaultTitle: "Chiến binh Kỷ luật",
  },
  streak_gold: {
    unlocked: "/badges/learner/streak_gold.svg",
    locked: "/badges/learner/streak_gold_locked.svg",
    tier: "gold",
    defaultTitle: "Bậc thầy Thói quen",
  },
  mastery_bronze: {
    unlocked: "/badges/learner/mastery_bronze.svg",
    locked: "/badges/learner/mastery_bronze_locked.svg",
    tier: "bronze",
    defaultTitle: "Toàn diện 4 Kỹ năng",
  },
  mastery_silver: {
    unlocked: "/badges/learner/mastery_silver.svg",
    locked: "/badges/learner/mastery_silver_locked.svg",
    tier: "silver",
    defaultTitle: "Chinh phục Full Mock",
  },
  mastery_gold: {
    unlocked: "/badges/learner/mastery_gold.svg",
    locked: "/badges/learner/mastery_gold_locked.svg",
    tier: "gold",
    defaultTitle: "Thạo dạng Chuyên sâu",
  },
  breakthrough_bronze: {
    unlocked: "/badges/learner/breakthrough_bronze.svg",
    locked: "/badges/learner/breakthrough_bronze_locked.svg",
    tier: "bronze",
    defaultTitle: "Bước nhảy Đầu tiên",
  },
  breakthrough_silver: {
    unlocked: "/badges/learner/breakthrough_silver.svg",
    locked: "/badges/learner/breakthrough_silver_locked.svg",
    tier: "silver",
    defaultTitle: "Chạm ngưỡng Bứt phá",
  },
  breakthrough_gold: {
    unlocked: "/badges/learner/breakthrough_gold.svg",
    locked: "/badges/learner/breakthrough_gold_locked.svg",
    tier: "gold",
    defaultTitle: "Cán đích Mục tiêu",
  },
};

export function isValidBadgeId(id: unknown): id is BadgeId {
  return typeof id === "string" && Object.prototype.hasOwnProperty.call(BADGE_ASSET_MAP, id);
}

export function getBadgeSvgSrc(badgeId: unknown, unlocked = true): string | null {
  if (!isValidBadgeId(badgeId)) return null;
  const entry = BADGE_ASSET_MAP[badgeId];
  return unlocked ? entry.unlocked : entry.locked;
}

export const BADGE_TIER_STYLE: Record<
  "bronze" | "silver" | "gold",
  { label: string; pillClass: string; dotClass: string; textClass: string }
> = {
  bronze: {
    label: "Đồng",
    pillClass: "bg-amber-50/95 border-amber-200 text-amber-900",
    dotClass: "bg-amber-700",
    textClass: "text-amber-800",
  },
  silver: {
    label: "Bạc",
    pillClass: "bg-slate-50/95 border-slate-300 text-slate-800",
    dotClass: "bg-slate-500",
    textClass: "text-slate-700",
  },
  gold: {
    label: "Vàng",
    pillClass: "bg-red-50/95 border-amber-300 text-[#932120]",
    dotClass: "bg-[#d49a1a]",
    textClass: "text-[#932120]",
  },
};
