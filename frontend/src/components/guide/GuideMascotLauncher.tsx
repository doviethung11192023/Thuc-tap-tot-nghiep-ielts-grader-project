"use client";

import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { GripHorizontal, Maximize2, Minimize2, Sparkles } from "lucide-react";
import { RobotMascotLottie } from "@/components/exam/tutor/RobotMascotLottie";
import { useDraggablePosition } from "@/components/exam/tutor/useDraggablePosition";
import { useResponsiveMascotScale } from "@/components/exam/tutor/useResponsiveMascotScale";

const MINIMIZED_STORAGE_KEY = "moonlab_guide_launcher_minimized_v1";

interface GuideMascotLauncherProps {
  botName: string;
  badgeLabel: string;
  mascotUrl: string;
  speed?: number;
  enabled?: boolean;
  onOpen: () => void;
}

export function GuideMascotLauncher({
  botName,
  badgeLabel,
  mascotUrl,
  speed = 0.85,
  enabled = true,
  onOpen,
}: GuideMascotLauncherProps) {
  const scale = useResponsiveMascotScale();
  const launcherRef = useRef<HTMLDivElement | null>(null);
  const [size, setSize] = useState({ w: 220, h: 136 });
  const [minimized, setMinimized] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const raf = window.requestAnimationFrame(() => {
      try {
        if (window.localStorage.getItem(MINIMIZED_STORAGE_KEY) === "1") {
          setMinimized(true);
        }
      } catch {}
    });
    return () => window.cancelAnimationFrame(raf);
  }, []);

  const updateMinimized = useCallback((next: boolean) => {
    setMinimized(next);
    try {
      window.localStorage.setItem(MINIMIZED_STORAGE_KEY, next ? "1" : "0");
    } catch {}
  }, []);

  useLayoutEffect(() => {
    if (minimized) return;
    const el = launcherRef.current;
    if (!el) return;
    const measure = () => {
      const w = Math.ceil(el.offsetWidth);
      const h = Math.ceil(el.offsetHeight);
      if (w > 0 && h > 0) {
        setSize((prev) => (prev.w === w && prev.h === h ? prev : { w, h }));
      }
    };
    measure();
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [botName, badgeLabel, scale.mascotSize, minimized]);

  const getDefaultPos = useCallback(
    // Mặc định góc dưới bên trái (dưới thanh menu trái): góc phải hay che số liệu/nút của trang
    (_vw: number, vh: number) => ({ x: scale.margin, y: vh - size.h - scale.margin }),
    [size.h, scale.margin]
  );
  const { pos, dragging, dragHandlers, consumeWasDragged } = useDraggablePosition({
    storageKey: "moonlab_guide_launcher_pos_v3",
    width: size.w,
    height: size.h,
    margin: scale.margin,
    getDefaultPos,
  });

  const handleClick = () => {
    if (consumeWasDragged()) return;
    onOpen();
  };

  if (minimized) {
    return (
      <div
        data-guide-ui="true"
        data-tour="guide-floating-launcher"
        className="fixed z-[95] hidden sm:inline-flex items-center gap-1 left-4 bottom-4 p-1 rounded-full bg-[#932120] text-white border-2 border-amber-300 shadow-[0_8px_20px_rgba(147,33,32,0.35)]"
      >
        <button
          type="button"
          onClick={onOpen}
          aria-label={`Mở ${botName}${badgeLabel ? ` · ${badgeLabel}` : ""}`}
          title={`Mở ${botName}`}
          className="min-h-[40px] pl-3 pr-2.5 rounded-full inline-flex items-center gap-1.5 text-xs font-extrabold hover:bg-[#7A1B1A] transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
        >
          <span className="w-2 h-2 rounded-full bg-amber-300 animate-pulse shrink-0" />
          <Sparkles className="w-3.5 h-3.5 text-amber-200 shrink-0" />
          <span className="whitespace-nowrap">{botName}</span>
        </button>
        <button
          type="button"
          onClick={() => updateMinimized(false)}
          aria-label="Mở rộng linh vật MoonGuide AI"
          title="Mở rộng MoonGuide AI"
          className="w-10 h-10 rounded-full inline-flex items-center justify-center bg-amber-300/20 hover:bg-amber-300/35 text-amber-100 transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 shrink-0"
        >
          <Maximize2 className="w-3.5 h-3.5" />
        </button>
      </div>
    );
  }

  return (
    <div
      ref={launcherRef}
      role="button"
      tabIndex={0}
      data-guide-ui="true"
      data-tour="guide-floating-launcher"
      aria-label={`Mở ${botName} · ${badgeLabel} (kéo để di chuyển)`}
      title={`Nhấn để mở ${botName} · Kéo để di chuyển`}
      style={
        pos
          ? {
              left: 0,
              top: 0,
              transform: `translate3d(${pos.x}px, ${pos.y}px, 0)${dragging ? " scale(1.05)" : ""}`,
              willChange: dragging ? "transform" : undefined,
            }
          : { left: scale.margin, bottom: scale.margin }
      }
      onPointerDown={dragHandlers.onPointerDown}
      onPointerMove={dragHandlers.onPointerMove}
      onPointerUp={dragHandlers.onPointerUp}
      onPointerCancel={dragHandlers.onPointerCancel}
      onClick={handleClick}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onOpen();
        }
      }}
      className={`fixed z-[95] hidden sm:flex group flex-col items-center select-none touch-none rounded-2xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400 focus-visible:ring-offset-2 ${
        dragging ? "cursor-grabbing" : "cursor-grab"
      }`}
    >
      <div className="pointer-events-none opacity-0 translate-y-1 group-hover:opacity-100 group-hover:translate-y-0 transition-all duration-200 mb-1 px-2.5 py-1 rounded-full bg-[#FFFDFB] border border-amber-300 shadow-md text-[11px] font-extrabold text-[#7A1B1A] flex items-center gap-1 whitespace-nowrap">
        <Sparkles className="w-3 h-3 text-amber-500" />
        <span>Chào bạn! Cần chỉ đường?</span>
      </div>

      <div className={`relative flex items-center justify-center ${scale.overlapClass}`}>
        <button
          type="button"
          onPointerDown={(e) => e.stopPropagation()}
          onClick={(e) => {
            e.stopPropagation();
            updateMinimized(true);
          }}
          aria-label="Thu gọn trợ lý MoonGuide"
          title="Thu gọn trợ lý"
          className="absolute -top-1 -right-1 z-20 w-7 h-7 rounded-full bg-white/95 hover:bg-amber-50 text-zinc-600 hover:text-[#932120] border border-zinc-200 shadow-sm flex items-center justify-center opacity-75 group-hover:opacity-100 focus-visible:opacity-100 transition-all cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
        >
          <Minimize2 className="w-3.5 h-3.5" />
        </button>
        <span
          aria-hidden="true"
          className="absolute inset-1 rounded-full bg-amber-400/25 blur-lg animate-tutor-halo pointer-events-none"
        />
        <span
          aria-hidden="true"
          className="absolute inset-2 rounded-full border-2 border-amber-300/65 opacity-0 group-hover:opacity-100 group-hover:scale-110 transition-all duration-300 pointer-events-none"
        />
        <div
          className={`relative z-10 drop-shadow-[0_10px_14px_rgba(147,33,32,0.22)] transition-transform duration-200 group-hover:scale-105 ${
            enabled && !dragging ? "animate-tutor-float" : ""
          }`}
        >
          <RobotMascotLottie
            src={mascotUrl}
            size={scale.mascotSize}
            speed={speed}
            enabled={enabled}
          />
        </div>
      </div>

      <span
        className={`relative z-10 inline-flex items-center rounded-full bg-[#932120] text-white font-extrabold shadow-[0_8px_20px_rgba(147,33,32,0.35)] border-2 border-amber-300 group-hover:bg-[#7A1B1A] transition-colors whitespace-nowrap ${scale.pillClass}`}
      >
        <span className="w-2 h-2 rounded-full bg-amber-300 animate-pulse shrink-0" />
        <span>{botName}</span>
        {badgeLabel && (
          <span className={`rounded-full bg-amber-200 font-bold text-amber-950 ${scale.badgeClass}`}>
            {badgeLabel}
          </span>
        )}
        <GripHorizontal className="w-3.5 h-3.5 text-amber-200/80 ml-0.5 shrink-0" />
      </span>
    </div>
  );
}
