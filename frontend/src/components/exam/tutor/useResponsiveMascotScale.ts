"use client";

import { useEffect, useState } from "react";

export interface ResponsiveMascotScale {
  mascotSize: number;
  pillClass: string;
  badgeClass: string;
  overlapClass: string;
  margin: number;
}

const DEFAULT_SCALE: ResponsiveMascotScale = {
  mascotSize: 96,
  pillClass: "px-3 py-1.5 text-xs gap-1.5",
  badgeClass: "px-1.5 py-0.5 text-[10px]",
  overlapClass: "-mb-3.5",
  margin: 16,
};

function computeMascotScale(vw: number): ResponsiveMascotScale {
  if (vw >= 1920) {
    return {
      mascotSize: 128,
      pillClass: "px-4 py-2 text-[13px] gap-2",
      badgeClass: "px-2 py-0.5 text-[11px]",
      overlapClass: "-mb-5",
      margin: 20,
    };
  }
  if (vw >= 1440) {
    return {
      mascotSize: 108,
      pillClass: "px-3.5 py-1.5 text-xs gap-1.5",
      badgeClass: "px-2 py-0.5 text-[10.5px]",
      overlapClass: "-mb-4",
      margin: 16,
    };
  }
  if (vw >= 1024) {
    return DEFAULT_SCALE;
  }
  return {
    mascotSize: 88,
    pillClass: "px-3 py-1 text-[11px] gap-1.5",
    badgeClass: "px-1.5 py-0.5 text-[9.5px]",
    overlapClass: "-mb-3.5",
    margin: 14,
  };
}

export function useResponsiveMascotScale(): ResponsiveMascotScale {
  const [scale, setScale] = useState<ResponsiveMascotScale>(DEFAULT_SCALE);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const update = () => {
      const vw = document.documentElement.clientWidth || window.innerWidth;
      const next = computeMascotScale(vw);
      setScale((prev) => (prev.mascotSize === next.mascotSize && prev.margin === next.margin ? prev : next));
    };
    const raf = window.requestAnimationFrame(update);
    window.addEventListener("resize", update);
    return () => {
      window.cancelAnimationFrame(raf);
      window.removeEventListener("resize", update);
    };
  }, []);

  return scale;
}
