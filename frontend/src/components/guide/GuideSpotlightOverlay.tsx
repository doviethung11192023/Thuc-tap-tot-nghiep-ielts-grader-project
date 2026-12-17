"use client";

import React, { useCallback, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { m } from "motion/react";
import { ArrowLeft, ArrowRight, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import { resolveTargetForRole } from "./guide-target-registry";
import { useGuideSpotlightScrollLock } from "./use-guide-spotlight-scroll-lock";
import { clipToVisible, computePopoverCoords, measureElementRect, measureTopInset, type CutoutRect } from "./guide-spotlight-math";
import type { GuideRole, GuideRolePack } from "@/types/site-guide";

// Đủ lâu để trang đích tải xong dữ liệu (hồ sơ học tập mất 1-3 giây), không đóng tour giữa chừng
const TARGET_WAIT_MS = 6000;


interface GuideSpotlightOverlayProps {
  role: GuideRole;
  pack: GuideRolePack;
}

export function GuideSpotlightOverlay({ role, pack }: GuideSpotlightOverlayProps) {
  const maskId = useId();
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const activeSpotlightTargetId = useSiteGuideStore((s) => s.activeSpotlightTargetId);
  const activeTourId = useSiteGuideStore((s) => s.activeTourId);
  const activeTourStepIndex = useSiteGuideStore((s) => s.activeTourStepIndex);
  const clearSpotlight = useSiteGuideStore((s) => s.clearSpotlight);
  const setTourStep = useSiteGuideStore((s) => s.setTourStep);
  const completeTour = useSiteGuideStore((s) => s.completeTour);
  const stopTour = useSiteGuideStore((s) => s.stopTour);
  const openConceptCard = useSiteGuideStore((s) => s.openConceptCard);

  const activeTour = activeTourId ? pack.tours.find((t) => t.id === activeTourId) ?? null : null;
  const activeStep = activeTour ? activeTour.steps[activeTourStepIndex] ?? null : null;
  const targetId = activeStep?.targetId ?? activeSpotlightTargetId;
  const spec = targetId ? resolveTargetForRole(targetId, role) : null;

  const [measured, setMeasured] = useState<{ targetId: string; rect: CutoutRect; topInset: number } | null>(null);
  const [viewport, setViewport] = useState({ w: 1280, h: 800 });
  const targetElRef = useRef<Element | null>(null);
  const rafRef = useRef<number | null>(null);

  const closeOverlay = useCallback(() => {
    if (activeTour) stopTour();
    else clearSpotlight();
  }, [activeTour, clearSpotlight, stopTour]);

  const scheduleMeasure = useCallback(() => {
    if (rafRef.current !== null) return;
    rafRef.current = window.requestAnimationFrame(() => {
      rafRef.current = null;
      const el = targetElRef.current;
      if (!el || !el.isConnected || !targetId) return;
      setMeasured({ targetId, rect: measureElementRect(el), topInset: measureTopInset() });
      setViewport({ w: window.innerWidth, h: window.innerHeight });
    });
  }, [targetId]);

  useEffect(() => {
    if (!targetId) {
      targetElRef.current = null;
      return;
    }
    if (!spec) {
      const id = window.setTimeout(closeOverlay, 0);
      return () => window.clearTimeout(id);
    }

    const currentTab = searchParams.get("tab");
    const needsRoute = pathname !== spec.route;
    const needsTab = Boolean(spec.tab && currentTab !== spec.tab);
    if (needsRoute || needsTab) {
      const nextUrl = spec.tab ? `${spec.route}?tab=${encodeURIComponent(spec.tab)}` : spec.route;
      router.push(nextUrl);
      return;
    }

    let cancelled = false;
    let resizeObs: ResizeObserver | null = null;
    let mutObs: MutationObserver | null = null;
    let timeoutId: number | null = null;

    const attachElement = (el: Element) => {
      if (cancelled) return;
      targetElRef.current = el;
      el.setAttribute("data-guide-active", "true");
      const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      el.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "center" });
      scheduleMeasure();
      resizeObs = new ResizeObserver(scheduleMeasure);
      resizeObs.observe(el);
      resizeObs.observe(document.body);
    };

    const existing = document.querySelector(spec.selector);
    if (existing) {
      attachElement(existing);
    } else {
      mutObs = new MutationObserver(() => {
        const found = document.querySelector(spec.selector);
        if (found) {
          mutObs?.disconnect();
          if (timeoutId !== null) window.clearTimeout(timeoutId);
          attachElement(found);
        }
      });
      mutObs.observe(document.body, { childList: true, subtree: true });
      timeoutId = window.setTimeout(() => {
        if (cancelled || targetElRef.current) return;
        mutObs?.disconnect();
        closeOverlay();
        toast.info(`Đã mở thẻ giải thích cho "${spec.label}" do mục này chưa hiển thị trên màn hình.`);
        if (spec.fallbackCardId) openConceptCard(spec.fallbackCardId);
      }, TARGET_WAIT_MS);
    }

    window.addEventListener("scroll", scheduleMeasure, { capture: true, passive: true });
    window.addEventListener("resize", scheduleMeasure, { passive: true });

    return () => {
      cancelled = true;
      mutObs?.disconnect();
      resizeObs?.disconnect();
      if (timeoutId !== null) window.clearTimeout(timeoutId);
      if (rafRef.current !== null) {
        window.cancelAnimationFrame(rafRef.current);
        rafRef.current = null;
      }
      targetElRef.current?.removeAttribute("data-guide-active");
      targetElRef.current = null;
      window.removeEventListener("scroll", scheduleMeasure, { capture: true });
      window.removeEventListener("resize", scheduleMeasure);
    };
  }, [targetId, spec, pathname, searchParams, router, scheduleMeasure, closeOverlay, openConceptCard]);

  useGuideSpotlightScrollLock(Boolean(targetId));

  useEffect(() => {
    if (!targetId) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopImmediatePropagation();
        closeOverlay();
      }
    };
    window.addEventListener("keydown", onKeyDown, { capture: true });
    return () => window.removeEventListener("keydown", onKeyDown, { capture: true });
  }, [targetId, closeOverlay]);

  const rect = targetId && measured?.targetId === targetId ? measured.rect : null;
  if (typeof document === "undefined" || !targetId || !spec || !rect) return null;
  // Chỉ soi phần phần tử nằm dưới header; khuất hẳn (vd. đổi cỡ cửa sổ) thì chỉ phủ tối, popover ở đầu vùng nội dung
  const topInset = measured?.topInset ?? 0;
  const visible = clipToVisible(rect, topInset, viewport.h);

  const totalSteps = activeTour ? activeTour.steps.length : 1;
  const isLastStep = !activeTour || activeTourStepIndex >= totalSteps - 1;
  const card = spec.fallbackCardId ? pack.cards.find((c) => c.id === spec.fallbackCardId) : null;
  const title = activeStep?.title ?? spec.label;
  const body = activeStep?.body ?? card?.summary ?? "Vùng chức năng được MoonBot đánh dấu cho bạn.";
  const popover = computePopoverCoords(visible ?? { ...rect, top: topInset, height: 0 }, viewport.w, viewport.h, topInset);

  const handleNext = () => {
    if (!activeTour) return clearSpotlight();
    if (isLastStep) completeTour(activeTour.id);
    else setTourStep(activeTourStepIndex + 1);
  };

  return createPortal(
    <div className="fixed inset-0 z-[120] pointer-events-none" data-guide-ui="true" data-guide-spotlight="true">
      <svg className="fixed inset-0 h-full w-full pointer-events-none" aria-hidden="true">
        <defs>
          <mask id={maskId}>
            <rect x="0" y="0" width="100%" height="100%" fill="white" />
            {visible && <rect x={visible.left} y={visible.top} width={visible.width} height={visible.height} rx="12" fill="black" />}
          </mask>
        </defs>
        <rect x="0" y="0" width="100%" height="100%" fill="rgba(17, 24, 39, 0.56)" mask={`url(#${maskId})`} />
        {visible && (
          <rect
            x={visible.left}
            y={visible.top}
            width={visible.width}
            height={visible.height}
            rx="12"
            fill="none"
            stroke="#f59e0b"
            strokeWidth="2.5"
          />
        )}
      </svg>

      <m.div
        role="dialog"
        aria-label={title}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.18 }}
        style={{ top: popover.top, left: popover.left, width: popover.width }}
        className="fixed pointer-events-auto rounded-2xl border-2 border-[#932120]/25 bg-[#FFFDFB] p-4 shadow-2xl text-slate-900"
      >
        <div className="flex items-start justify-between gap-2 mb-2">
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-900 border border-amber-300">
              <Sparkles className="h-3 w-3" />
              {activeTour ? `Bước ${activeTourStepIndex + 1}/${totalSteps}` : "MoonBot Chỉ điểm"}
            </span>
          </div>
          <button
            type="button"
            onClick={closeOverlay}
            aria-label="Đóng hướng dẫn spotlight"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <h3 className="text-sm font-bold text-[#7A1B1A] mb-1.5">{title}</h3>
        <p className="text-xs leading-relaxed text-slate-700 mb-3">{body}</p>

        <div className="flex items-center justify-between gap-2">
          {card && !activeTour ? (
            <button
              type="button"
              onClick={() => {
                clearSpotlight();
                openConceptCard(card.id);
              }}
              className="text-xs font-semibold text-[#932120] hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] rounded px-1 py-1"
            >
              Xem giải thích chi tiết
            </button>
          ) : activeTour && activeTourStepIndex > 0 ? (
            <button
              type="button"
              onClick={() => setTourStep(activeTourStepIndex - 1)}
              className="inline-flex min-h-[38px] items-center gap-1 rounded-xl border border-slate-200 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Trước
            </button>
          ) : (
            <span />
          )}

          <button
            type="button"
            onClick={handleNext}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-[#932120] px-3.5 text-xs font-bold text-white hover:bg-[#7A1B1A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] focus-visible:ring-offset-2"
          >
            {activeStep?.ctaLabel || (isLastStep ? "Đã hiểu" : "Tiếp theo")}
            {!isLastStep && <ArrowRight className="h-3.5 w-3.5" />}
          </button>
        </div>
      </m.div>
    </div>,
    document.body
  );
}
