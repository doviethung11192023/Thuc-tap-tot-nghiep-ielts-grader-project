"use client";

import React from "react";
import { Compass } from "lucide-react";
import { useSiteGuideStore } from "@/stores/site-guide-store";

interface GuideHeaderTriggerProps {
  compact?: boolean;
  className?: string;
}

export function GuideHeaderTrigger({ compact = false, className = "" }: GuideHeaderTriggerProps) {
  const open = useSiteGuideStore((s) => s.open);
  const toggleOpen = useSiteGuideStore((s) => s.toggleOpen);

  return (
    <button
      type="button"
      data-guide-ui="true"
      data-tour="guide-header-trigger"
      aria-label="Mở MoonBot Hướng dẫn"
      aria-expanded={open}
      onClick={toggleOpen}
      className={`inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] focus-visible:ring-offset-2 ${
        open
          ? "border-[#932120] bg-[#932120] text-white"
          : "border-amber-300 bg-amber-100 text-amber-950 hover:bg-amber-200/80"
      } ${className}`}
    >
      <Compass className="h-4 w-4 shrink-0" />
      <span className={compact ? "hidden sm:inline" : "inline"}>Hướng dẫn</span>
    </button>
  );
}
