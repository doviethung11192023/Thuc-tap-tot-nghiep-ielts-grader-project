"use client";

import React from "react";

export interface MoonLabLogoProps {
  variant?: "on-crimson" | "on-light" | "mark-only";
  size?: "sm" | "md" | "lg";
  subtitle?: string;
  showWordmark?: boolean;
  className?: string;
}

const SIZE_MAP = {
  sm: { box: 32, titleClass: "text-sm", subClass: "text-[10px]" },
  md: { box: 36, titleClass: "text-lg", subClass: "text-[10px]" },
  lg: { box: 48, titleClass: "text-2xl", subClass: "text-xs" },
} as const;

/**
 * Logo thương hiệu MoonLab IELTS đồng bộ ngôn ngữ Minimalist Academic Crest:
 * Trăng khuyết hình học + Ngòi bút/Trang sách mở "M" + Tinh tú vàng kim (#d49a1a / #f5c84c).
 * Render bằng React TSX <svg> thuần (không external file, không ID collision).
 */
export function MoonLabLogo({
  variant = "on-light",
  size = "md",
  subtitle,
  showWordmark = true,
  className = "",
}: MoonLabLogoProps) {
  const { box, titleClass, subClass } = SIZE_MAP[size];
  const onCrimson = variant === "on-crimson";
  const renderText = showWordmark && variant !== "mark-only";

  const squircleFill = onCrimson ? "#ffffff" : "#932120";
  const squircleStroke = onCrimson ? "rgba(255,255,255,0.45)" : "rgba(255,255,255,0.18)";
  const glyphColor = onCrimson ? "#932120" : "#ffffff";
  const sparkColor = onCrimson ? "#d49a1a" : "#f5c84c";

  return (
    <div className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width={box}
        height={box}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className={`shrink-0 ${size === "lg" ? "drop-shadow-md" : "drop-shadow-xs"}`}
      >
        {/* Academic Crest Squircle */}
        <rect x="1" y="1" width="38" height="38" rx="11" fill={squircleFill} />
        <rect x="2.5" y="2.5" width="35" height="35" rx="9.5" stroke={squircleStroke} strokeWidth="1" />

        {/* Geometric Crescent Moon Arc */}
        <path
          d="M23.5 8.5C15.8 8.8 9.8 14.9 9.8 22.4C9.8 29.8 15.7 35.6 23.1 35.6C26.5 35.6 29.6 34.3 32 32.1C28.8 33.4 25.1 33.3 21.8 31.3C16.2 27.9 14.3 20.6 17.6 15C19.1 12.4 21.2 10.2 23.5 8.5Z"
          fill={glyphColor}
          fillOpacity="0.92"
        />

        {/* Minimalist Academic "M" Crest / Open Book Wing */}
        <path
          d="M19.5 27.5V16.8L24.5 22.3L29.5 16.8V27.5"
          stroke={glyphColor}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Warm Gold AI Star Spark */}
        <path
          d="M30.5 7.5L31.4 10.1L34 11L31.4 11.9L30.5 14.5L29.6 11.9L27 11L29.6 10.1L30.5 7.5Z"
          fill={sparkColor}
        />
      </svg>

      {renderText && (
        <div className="min-w-0 leading-none">
          <div className="flex items-center gap-1.5">
            <span
              className={`font-extrabold tracking-tight ${titleClass} ${
                onCrimson ? "text-white" : "text-zinc-900"
              }`}
            >
              Moon<span className={onCrimson ? "text-[#fde68a]" : "text-[#932120]"}>Lab</span>
            </span>
            {!subtitle && (
              <span
                className={`px-1.5 py-0.5 rounded-md text-[9px] font-black uppercase tracking-wider ${
                  onCrimson
                    ? "bg-white/15 text-amber-100 border border-white/20"
                    : "bg-red-50 text-[#932120] border border-red-200/80"
                }`}
              >
                IELTS
              </span>
            )}
          </div>
          {subtitle && (
            <div
              className={`${subClass} uppercase tracking-widest font-bold mt-1 truncate ${
                onCrimson ? "text-red-100/90" : "text-zinc-500"
              }`}
            >
              {subtitle}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
