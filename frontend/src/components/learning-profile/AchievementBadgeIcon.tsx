"use client";

import React from "react";
import { BADGE_ASSET_MAP, getBadgeSvgSrc, isValidBadgeId } from "@/lib/badge-assets";

export interface AchievementBadgeIconProps {
  badgeId: string;
  unlocked?: boolean;
  size?: number;
  surface?: "light" | "crimson" | "dark";
  title?: string;
  className?: string;
}

/**
 * Hiển thị SVG huy hiệu qua <img> sandboxed (KHÔNG dangerouslySetInnerHTML / <object>)
 * để trình duyệt khóa hoàn toàn script/XML DOM khỏi cây DOM ứng dụng.
 */
export function AchievementBadgeIcon({
  badgeId,
  unlocked = true,
  size = 20,
  surface = "light",
  title,
  className = "",
}: AchievementBadgeIconProps) {
  const src = getBadgeSvgSrc(badgeId, unlocked);
  if (!src || !isValidBadgeId(badgeId)) return null;

  const fallbackLabel = BADGE_ASSET_MAP[badgeId].defaultTitle;
  const label = title || `${fallbackLabel}${unlocked ? "" : " (Chưa mở khóa)"}`;

  // eslint-disable-next-line @next/next/no-img-element
  const img = (
    <img
      src={src}
      width={size}
      height={size}
      alt={label}
      decoding="async"
      loading="lazy"
      draggable={false}
      className={`block object-contain select-none shrink-0 ${unlocked ? "" : "opacity-85"}`}
    />
  );

  if (surface === "crimson") {
    const haloSize = size + 4;
    return (
      <span
        title={label}
        style={{ width: haloSize, height: haloSize }}
        className={`inline-flex items-center justify-center rounded-full bg-white ring-1 ring-white/40 shadow-2xs shrink-0 ${className}`}
      >
        {img}
      </span>
    );
  }

  return (
    <span
      title={label}
      className={`inline-flex items-center justify-center shrink-0 ${className}`}
    >
      {img}
    </span>
  );
}
