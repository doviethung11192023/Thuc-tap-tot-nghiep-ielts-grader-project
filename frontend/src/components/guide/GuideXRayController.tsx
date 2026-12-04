"use client";

import React, { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { ScanEye, X } from "lucide-react";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import { resolveTargetForRole } from "./guide-target-registry";
import type { GuideRole, GuideRolePack } from "@/types/site-guide";

interface GuideXRayControllerProps {
  role: GuideRole;
  pack: GuideRolePack;
}

function hasOpenModal(): boolean {
  if (typeof document === "undefined") return false;
  return Boolean(document.querySelector("[aria-modal='true']"));
}

export function GuideXRayController({ role, pack }: GuideXRayControllerProps) {
  const xrayEnabled = useSiteGuideStore((s) => s.xrayEnabled);
  const setXrayEnabled = useSiteGuideStore((s) => s.setXrayEnabled);
  const openConceptCard = useSiteGuideStore((s) => s.openConceptCard);
  const [modalActive, setModalActive] = useState(false);

  useEffect(() => {
    if (!xrayEnabled) {
      delete document.body.dataset.xray;
      return;
    }

    const syncModal = () => {
      const blocked = hasOpenModal();
      setModalActive(blocked);
      if (blocked) delete document.body.dataset.xray;
      else document.body.dataset.xray = "on";
    };

    syncModal();
    const obs = new MutationObserver(syncModal);
    obs.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["aria-modal"] });

    return () => {
      obs.disconnect();
      delete document.body.dataset.xray;
    };
  }, [xrayEnabled]);

  useEffect(() => {
    if (!xrayEnabled || modalActive) return;

    const onCaptureClick = (e: MouseEvent) => {
      const target = e.target as HTMLElement | null;
      if (!target || target.closest("[data-guide-ui='true']")) return;
      const tourEl = target.closest("[data-tour]");
      if (!tourEl) return;

      const tourId = tourEl.getAttribute("data-tour");
      if (!tourId) return;

      const cardByTarget = pack.cards.find((c) => c.targetId === tourId);
      const spec = resolveTargetForRole(tourId, role);
      const cardId = cardByTarget?.id ?? spec?.fallbackCardId;
      if (!cardId) return;

      e.preventDefault();
      e.stopPropagation();
      openConceptCard(cardId);
    };

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopImmediatePropagation();
        setXrayEnabled(false);
      }
    };

    document.addEventListener("click", onCaptureClick, { capture: true });
    window.addEventListener("keydown", onKeyDown, { capture: true });
    return () => {
      document.removeEventListener("click", onCaptureClick, { capture: true });
      window.removeEventListener("keydown", onKeyDown, { capture: true });
    };
  }, [xrayEnabled, modalActive, pack.cards, role, openConceptCard, setXrayEnabled]);

  if (typeof document === "undefined" || !xrayEnabled || modalActive) return null;

  return createPortal(
    <div
      data-guide-ui="true"
      className="fixed bottom-4 left-1/2 -translate-x-1/2 z-[100] flex items-center gap-2.5 rounded-full border border-amber-300 bg-amber-50/95 px-4 py-2 text-xs font-medium text-amber-950 shadow-lg backdrop-blur-md max-w-[calc(100vw-24px)]"
    >
      <ScanEye className="h-4 w-4 shrink-0 text-[#932120]" />
      <span className="truncate">Chế độ Soi luật (X-Ray): chạm vùng viền nét đứt để giải mã</span>
      <button
        type="button"
        onClick={() => setXrayEnabled(false)}
        aria-label="Tắt chế độ X-Ray"
        className="inline-flex min-h-[36px] min-w-[36px] shrink-0 items-center gap-1 rounded-full bg-[#932120] px-3 text-[11px] font-bold text-white hover:bg-[#7A1B1A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
      >
        <X className="h-3.5 w-3.5" />
        <span>Tắt</span>
      </button>
    </div>,
    document.body
  );
}
