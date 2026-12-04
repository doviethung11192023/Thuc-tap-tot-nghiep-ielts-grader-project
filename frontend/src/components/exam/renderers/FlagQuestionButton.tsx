"use client";

import React from "react";
import { Flag } from "lucide-react";

interface FlagQuestionButtonProps {
  label: string;
  isFlagged: boolean;
  onClick: () => void;
  variant?: "row" | "badge";
  baseBadgeClass?: string;
  className?: string;
}

export function FlagQuestionButton({
  label,
  isFlagged,
  onClick,
  variant = "row",
  baseBadgeClass = "",
  className = "",
}: FlagQuestionButtonProps) {
  const ariaLabel = isFlagged
    ? `Bỏ đánh dấu xem lại câu ${label}`
    : `Đánh dấu xem lại câu ${label}`;

  if (variant === "badge") {
    return (
      <button
        type="button"
        tabIndex={-1}
        aria-pressed={isFlagged}
        aria-label={ariaLabel}
        title={isFlagged ? `Đã đánh dấu câu ${label} — nhấn để bỏ` : `Nhấn để đánh dấu xem lại câu ${label}`}
        onClick={(e) => {
          e.stopPropagation();
          onClick();
        }}
        className={`group/flag inline-flex items-center justify-center gap-0.5 transition-all cursor-pointer select-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${baseBadgeClass} ${
          isFlagged
            ? "!bg-amber-500 !text-white !border-amber-600 shadow-xs"
            : "hover:!bg-amber-100 hover:!text-amber-900"
        } ${className}`.trim()}
      >
        <span>{label}</span>
        <Flag
          className={`w-2.5 h-2.5 shrink-0 pointer-events-none transition-all ${
            isFlagged
              ? "inline-block fill-white text-white"
              : "hidden group-hover/flag:inline-block text-amber-700 fill-amber-200"
          }`}
        />
      </button>
    );
  }

  return (
    <button
      type="button"
      aria-pressed={isFlagged}
      aria-label={ariaLabel}
      title={isFlagged ? "Bỏ đánh dấu xem lại" : "Đánh dấu xem lại câu này"}
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
      className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] font-bold border transition-colors shrink-0 cursor-pointer select-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 ${
        isFlagged
          ? "border-amber-400 bg-amber-50 text-amber-800 shadow-2xs"
          : "border-zinc-200 bg-white text-zinc-500 hover:text-amber-700 hover:border-amber-300 hover:bg-amber-50/70"
      } ${className}`.trim()}
    >
      <Flag
        className={`w-3.5 h-3.5 shrink-0 ${
          isFlagged ? "fill-amber-500 text-amber-500" : "text-zinc-400"
        }`}
      />
      <span className="hidden sm:inline">{isFlagged ? "Đã đánh dấu" : "Xem lại"}</span>
    </button>
  );
}
