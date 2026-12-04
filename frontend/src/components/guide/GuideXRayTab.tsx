"use client";

import React, { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { ChevronDown, ChevronUp, Crosshair, ExternalLink, Play, ScanEye, Search } from "lucide-react";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import { isAllowedRouteForRole, resolveTargetForRole } from "./guide-target-registry";
import type { GuideRole, GuideRolePack } from "@/types/site-guide";

interface GuideXRayTabProps {
  role: GuideRole;
  pack: GuideRolePack;
}

export function GuideXRayTab({ role, pack }: GuideXRayTabProps) {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const xrayEnabled = useSiteGuideStore((s) => s.xrayEnabled);
  const setXrayEnabled = useSiteGuideStore((s) => s.setXrayEnabled);
  const selectedConceptId = useSiteGuideStore((s) => s.selectedConceptId);
  const openConceptCard = useSiteGuideStore((s) => s.openConceptCard);
  const startSpotlight = useSiteGuideStore((s) => s.startSpotlight);
  const startTour = useSiteGuideStore((s) => s.startTour);
  const setOpen = useSiteGuideStore((s) => s.setOpen);

  const [expandedId, setExpandedId] = useState<string | null>(selectedConceptId || pack.cards[0]?.id || null);
  const activeCardId = selectedConceptId ?? expandedId;

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return pack.cards;
    return pack.cards.filter(
      (c) =>
        c.title.toLowerCase().includes(q) ||
        c.summary.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        (c.badge && c.badge.toLowerCase().includes(q))
    );
  }, [pack.cards, query]);

  return (
    <div className="space-y-3">
      <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 flex items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-xs font-bold text-amber-950">
            <ScanEye className="h-4 w-4 text-[#932120]" />
            <span>Chế độ Soi luật trực tiếp (X-Ray)</span>
          </div>
          <p className="text-[11px] text-amber-900 mt-0.5">
            Tô viền nét đứt các khu vực trên trang; bấm vào để xem luật tính & quy trình.
          </p>
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={xrayEnabled}
          aria-label="Bật tắt chế độ Soi luật X-Ray"
          onClick={() => setXrayEnabled(!xrayEnabled)}
          className={`inline-flex min-h-[40px] shrink-0 items-center rounded-xl px-3 text-xs font-bold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] ${
            xrayEnabled
              ? "bg-[#932120] text-white"
              : "border border-amber-400 bg-white text-amber-950 hover:bg-amber-100"
          }`}
        >
          {xrayEnabled ? "Đang bật" : "Bật X-Ray"}
        </button>
      </div>

      <div className="relative">
        <Search className="h-3.5 w-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Tìm luật tính band, streak, SOP..."
          aria-label="Tìm thẻ giải thích"
          className="w-full min-h-[40px] rounded-xl border border-slate-200 bg-white pl-8 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-[#932120] focus:outline-none focus:ring-2 focus:ring-[#932120]/20"
        />
      </div>

      <div className="space-y-2">
        {filtered.map((card) => {
          const isExpanded = activeCardId === card.id;
          const validTarget = card.targetId ? resolveTargetForRole(card.targetId, role) : null;
          const validRoute =
            card.relatedRoute && isAllowedRouteForRole(card.relatedRoute, role) ? card.relatedRoute : null;

          return (
            <div
              key={card.id}
              className={`rounded-xl border transition-colors ${
                isExpanded ? "border-[#932120]/40 bg-[#FFFDFB]" : "border-slate-200 bg-white"
              }`}
            >
              <button
                type="button"
                aria-expanded={isExpanded}
                onClick={() => {
                  if (isExpanded) {
                    openConceptCard("");
                    setExpandedId(null);
                  } else {
                    openConceptCard(card.id);
                    setExpandedId(card.id);
                  }
                }}
                className="flex w-full min-h-[44px] items-center justify-between gap-2 p-3 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] rounded-xl"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5 mb-1">
                    <span className="rounded-md bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                      {card.category}
                    </span>
                    {card.badge && (
                      <span className="rounded-md bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                        {card.badge}
                      </span>
                    )}
                  </div>
                  <p className="text-xs font-bold text-slate-900">{card.title}</p>
                </div>
                {isExpanded ? (
                  <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                ) : (
                  <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                )}
              </button>

              {isExpanded && (
                <div className="border-t border-slate-100 px-3 pb-3 pt-2.5 space-y-2.5 text-xs">
                  <p className="text-slate-700 leading-relaxed">{card.summary}</p>
                  {card.formula && (
                    <div className="rounded-lg border border-amber-200 bg-amber-50/70 px-2.5 py-2 text-[11px] font-semibold text-amber-950">
                      {card.formula}
                    </div>
                  )}
                  <ul className="space-y-1 text-[11px] text-slate-700 list-disc pl-4">
                    {card.sopSteps.map((step, idx) => (
                      <li key={idx} className="leading-relaxed">
                        {step}
                      </li>
                    ))}
                  </ul>
                  <div className="flex flex-wrap gap-2 pt-1">
                    {validTarget && (
                      <button
                        type="button"
                        onClick={() => {
                          setOpen(false);
                          startSpotlight(validTarget.id);
                        }}
                        className="inline-flex min-h-[36px] items-center gap-1 rounded-lg bg-[#932120] px-2.5 text-[11px] font-bold text-white hover:bg-[#7A1B1A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
                      >
                        <Crosshair className="h-3.5 w-3.5" />
                        <span>Soi vị trí trên trang</span>
                      </button>
                    )}
                    {card.tourId && (
                      <button
                        type="button"
                        onClick={() => startTour(card.tourId!)}
                        className="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-[#932120]/30 bg-[#932120]/10 px-2.5 text-[11px] font-bold text-[#932120] hover:bg-[#932120]/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
                      >
                        <Play className="h-3.5 w-3.5" />
                        <span>Chạy Tour</span>
                      </button>
                    )}
                    {!validTarget && validRoute && (
                      <button
                        type="button"
                        onClick={() => {
                          setOpen(false);
                          router.push(validRoute);
                        }}
                        className="inline-flex min-h-[36px] items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 text-[11px] font-semibold text-slate-800 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120]"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                        <span>Mở trang liên quan</span>
                      </button>
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
