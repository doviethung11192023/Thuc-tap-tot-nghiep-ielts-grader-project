import type { BaselineSource } from "@/types/learning-profile";

export interface BaselineBadgeMeta {
  label: string;
  shortLabel: string;
  badgeClass: string;
  isVerified: boolean;
}

const META_MAP: Record<BaselineSource, BaselineBadgeMeta> = {
  placement_test: {
    label: "Đã đo bằng Placement Test",
    shortLabel: "Placement",
    badgeClass: "bg-emerald-50 text-emerald-800 border-emerald-200",
    isVerified: true,
  },
  auto_first_valid: {
    label: "Tự động khóa từ bài đạt chuẩn BR-28",
    shortLabel: "Auto BR-28",
    badgeClass: "bg-sky-50 text-sky-800 border-sky-200",
    isVerified: true,
  },
  admin_verified: {
    label: "Quản trị viên đã xác thực",
    shortLabel: "Admin",
    badgeClass: "bg-blue-50 text-blue-800 border-blue-200",
    isVerified: true,
  },
  legacy_self_reported: {
    label: "Dữ liệu tự khai cũ (Cần chuẩn hóa)",
    shortLabel: "Tự khai (cũ)",
    badgeClass: "bg-amber-50 text-amber-800 border-amber-200",
    isVerified: false,
  },
  unmeasured: {
    label: "Chưa đo trình độ đầu vào",
    shortLabel: "Chưa đo",
    badgeClass: "bg-zinc-100 text-zinc-700 border-zinc-200",
    isVerified: false,
  },
};

export function getBaselineMeta(source?: BaselineSource | string | null): BaselineBadgeMeta {
  const key = (source || "unmeasured") as BaselineSource;
  return META_MAP[key] || META_MAP.unmeasured;
}
