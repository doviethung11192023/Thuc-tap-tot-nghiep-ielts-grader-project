"use client";

import React, { useEffect, useRef, useState } from "react";

interface RobotMascotLottieProps {
  src?: string | null;
  animationData?: Record<string, unknown> | null;
  size?: number;
  aspectRatio?: number;
  innerScale?: number;
  speed?: number;
  enabled?: boolean;
  className?: string;
}

const DEFAULT_MASCOT_SRC = "/animations/ai-tutor-robot.json";
const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(/\/+$/, "");
const animCache = new Map<string, Promise<Record<string, unknown> | null>>();

export function resolveMascotSrc(src?: string | null, fallback = DEFAULT_MASCOT_SRC): string {
  const s = (src || "").trim() || fallback;
  if (s.startsWith("/api/")) return `${API_BASE}${s}`;
  return s;
}

function loadMascotAnimationData(resolvedSrc: string): Promise<Record<string, unknown> | null> {
  const cached = animCache.get(resolvedSrc);
  if (cached) return cached;
  const req = fetch(resolvedSrc)
    .then((res) => (res.ok ? res.json() : null))
    .then((data) => {
      if (!data) animCache.delete(resolvedSrc);
      return data as Record<string, unknown> | null;
    })
    .catch(() => {
      animCache.delete(resolvedSrc);
      return null;
    });
  animCache.set(resolvedSrc, req);
  return req;
}

export function RobotMascotLottie({
  src,
  animationData,
  size = 56,
  aspectRatio = 1,
  innerScale,
  speed = 0.85,
  enabled = true,
  className = "",
}: RobotMascotLottieProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [loadedKey, setLoadedKey] = useState<string | null>(null);
  const resolvedSrc = resolveMascotSrc(src);
  const renderKey = animationData ? "inline-data" : resolvedSrc;
  const effectiveScale =
    innerScale ?? (size < 56 ? 1 : resolvedSrc.includes("site-guide-scifi-ai") ? 1.22 : 1.08);

  useEffect(() => {
    let active = true;
    let anim: {
      destroy: () => void;
      setSpeed: (s: number) => void;
      pause: () => void;
      play: () => void;
      goToAndStop: (frame: number, isFrame?: boolean) => void;
    } | null = null;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const shouldAnimate = enabled && !prefersReduced;

    const onVisibility = () => {
      if (!anim || !shouldAnimate) return;
      if (document.hidden) anim.pause();
      else anim.play();
    };

    (async () => {
      try {
        const [lottieMod, data] = await Promise.all([
          import("lottie-web/build/player/lottie_light"),
          animationData ? Promise.resolve(animationData) : loadMascotAnimationData(resolvedSrc),
        ]);
        if (!active || !containerRef.current || !data) return;

        const lottie = lottieMod.default || lottieMod;
        const cloned =
          typeof structuredClone === "function"
            ? structuredClone(data)
            : JSON.parse(JSON.stringify(data));
        anim = lottie.loadAnimation({
          container: containerRef.current,
          renderer: "svg",
          loop: shouldAnimate,
          autoplay: shouldAnimate,
          animationData: cloned,
        });
        anim.setSpeed(Math.max(0.5, Math.min(2.0, speed)));
        if (!shouldAnimate) {
          anim.goToAndStop(18, true);
        }
        setLoadedKey(renderKey);
        document.addEventListener("visibilitychange", onVisibility);
      } catch {
        // Fallback badge stays visible when memory/chunk load fails
      }
    })();

    return () => {
      active = false;
      document.removeEventListener("visibilitychange", onVisibility);
      anim?.destroy();
    };
  }, [animationData, resolvedSrc, renderKey, enabled, speed]);

  const ready = loadedKey === renderKey;

  return (
    <div
      style={{ width: size, height: Math.round(size * aspectRatio) }}
      className={`relative flex items-center justify-center shrink-0 select-none ${className}`}
      aria-hidden="true"
    >
      <div
        ref={containerRef}
        style={effectiveScale !== 1 ? { transform: `scale(${effectiveScale})` } : undefined}
        className="w-full h-full origin-center"
      />
      {!ready && (
        <div className="absolute inset-1 rounded-full bg-sky-100 border border-sky-300 flex items-center justify-center text-sky-700 font-black text-xs">
          AI
        </div>
      )}
    </div>
  );
}
