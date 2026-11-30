"use client";

import React from "react";
import { Check, CheckCircle2, Loader2, Lock, Pin, RotateCw } from "lucide-react";
import { m } from "motion/react";
import { BorderBeam } from "@/components/motion";
import { AchievementBadgeIcon } from "./AchievementBadgeIcon";
import type { LearnerBadgeItem } from "@/types/learning-profile";

export const TIER_STYLE: Record<
  string,
  { label: string; card: string; pill: string; bar: string; backAccent: string }
> = {
  bronze: {
    label: "Đồng",
    card: "bg-orange-50/75 border-orange-300",
    pill: "bg-orange-100 text-orange-800 border-orange-300",
    bar: "bg-orange-600",
    backAccent: "text-orange-300",
  },
  silver: {
    label: "Bạc",
    card: "bg-slate-50 border-slate-300",
    pill: "bg-slate-200 text-slate-800 border-slate-300",
    bar: "bg-slate-600",
    backAccent: "text-slate-200",
  },
  gold: {
    label: "Vàng",
    card: "bg-amber-50/85 border-amber-300",
    pill: "bg-amber-100 text-amber-900 border-amber-300",
    bar: "bg-amber-500",
    backAccent: "text-amber-300",
  },
};

interface BadgeShowcaseCardProps {
  badge: LearnerBadgeItem;
  pillarTitle: string;
  isFlipped: boolean;
  isEquipped: boolean;
  isEquipping: boolean;
  prefersReduced: boolean;
  onToggleFlip: (id: string) => void;
  onEquipToggle: (badge: LearnerBadgeItem, isCurrentlyEquipped: boolean) => void;
}

export function BadgeShowcaseCard({
  badge: b,
  pillarTitle,
  isFlipped,
  isEquipped,
  isEquipping,
  prefersReduced,
  onToggleFlip,
  onEquipToggle,
}: BadgeShowcaseCardProps) {
  const st = TIER_STYLE[b.tier] || TIER_STYLE.bronze;

  if (!b.unlocked) {
    return (
      <div className="p-3 rounded-xl border bg-white border-zinc-200 opacity-90 min-h-[124px] flex flex-col justify-between">
        <div className="flex items-start gap-3">
          <AchievementBadgeIcon badgeId={b.id} unlocked={false} size={48} surface="light" />
          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between gap-1.5 mb-1">
              <span className="text-xs font-bold text-zinc-800 flex items-center gap-1 truncate">
                <Lock className="w-3 h-3 text-zinc-400 shrink-0" />
                <span className="truncate">{b.title}</span>
              </span>
              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border shrink-0 ${st.pill}`}>
                {st.label}
              </span>
            </div>
            <p className="text-[11px] text-zinc-600 leading-snug line-clamp-2">{b.description}</p>
          </div>
        </div>
        <div className="flex items-center gap-2 pt-2">
          <div className="flex-1 h-1.5 bg-zinc-200 rounded-full overflow-hidden">
            <m.div
              className={`${st.bar} h-full rounded-full origin-left`}
              initial={prefersReduced ? false : { width: 0 }}
              whileInView={{ width: `${b.progress_pct}%` }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.6, ease: "easeOut" }}
              style={prefersReduced ? { width: `${b.progress_pct}%` } : undefined}
            />
          </div>
          <span className="text-[10px] font-mono font-bold text-zinc-700 tabular-nums whitespace-nowrap">
            {b.current_value}/{b.target_value} · {b.progress_pct}%
          </span>
        </div>
      </div>
    );
  }

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => onToggleFlip(b.id)}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onToggleFlip(b.id);
        }
      }}
      aria-pressed={isFlipped}
      aria-label={`${b.title} (${st.label}) — nhấn để lật xem chi tiết`}
      className="w-full text-left badge-3d-scene cursor-pointer rounded-xl block focus-visible:outline-2 focus-visible:outline-[#932120]"
    >
      <div className={`badge-3d-inner min-h-[124px] ${isFlipped ? "is-flipped" : ""}`}>
        {/* Front face */}
        <div
          className={`badge-3d-face relative p-3 rounded-xl border min-h-[124px] flex flex-col justify-between overflow-hidden shadow-2xs ${
            isEquipped ? "ring-2 ring-[#932120]/30 border-[#932120]/40 bg-white" : st.card
          }`}
        >
          {b.tier === "gold" && <BorderBeam tone="gold" duration={9} />}
          {!prefersReduced && <span aria-hidden="true" className="badge-sheen-overlay" />}

          <div className="relative z-10 flex items-start gap-3">
            <AchievementBadgeIcon badgeId={b.id} unlocked size={52} surface="light" />
            <div className="flex-1 min-w-0">
              <div className="flex items-center justify-between gap-1.5 mb-1">
                <span className="text-xs font-black text-zinc-900 flex items-center gap-1 truncate">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                  <span className="truncate">{b.title}</span>
                </span>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border shrink-0 ${st.pill}`}>
                  {st.label}
                </span>
              </div>
              <p className="text-[11px] text-zinc-700 leading-snug line-clamp-2">{b.description}</p>
            </div>
          </div>

          <div className="flex items-center justify-between gap-2 pt-2 relative z-10">
            <button
              type="button"
              data-testid={`badge-equip-btn-${b.id}`}
              disabled={isEquipping}
              onClick={(e) => {
                e.stopPropagation();
                onEquipToggle(b, isEquipped);
              }}
              className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold border transition-colors cursor-pointer ${
                isEquipped
                  ? "bg-[#932120] text-white border-[#932120] hover:bg-[#7a1a19]"
                  : "bg-white/95 text-zinc-700 border-zinc-300 hover:border-[#932120] hover:text-[#932120]"
              }`}
              title={isEquipped ? "Đang ghim cạnh tên — bấm để ẩn" : "Ghim huy hiệu này cạnh tên"}
            >
              {isEquipping ? (
                <Loader2 className="w-2.5 h-2.5 animate-spin" />
              ) : isEquipped ? (
                <Check className="w-2.5 h-2.5" />
              ) : (
                <Pin className="w-2.5 h-2.5" />
              )}
              <span>{isEquipped ? "Đang ghim" : "Ghim cạnh tên"}</span>
            </button>

            <span className="text-[10px] font-mono font-bold text-zinc-800 inline-flex items-center gap-1 whitespace-nowrap">
              <RotateCw className="w-2.5 h-2.5 text-zinc-500" />
              {b.current_value}/{b.target_value}
            </span>
          </div>
        </div>

        {/* Back face */}
        <div className="badge-3d-back p-3 rounded-xl border border-zinc-800 bg-gradient-to-br from-zinc-900 to-zinc-800 text-zinc-50 flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between gap-2">
            <span className={`text-[10px] font-black uppercase tracking-wider ${st.backAccent}`}>
              Huy hiệu {st.label}
            </span>
            <span className="text-[10px] text-emerald-400 font-bold">Đã mở khóa</span>
          </div>
          <p className="text-[11px] text-zinc-200 leading-snug line-clamp-2">{b.description}</p>
          <div className="flex items-center justify-between text-[10px] text-zinc-400 font-medium">
            <span>{pillarTitle}</span>
            <span className="inline-flex items-center gap-1 text-zinc-300">
              <RotateCw className="w-2.5 h-2.5" /> Lật lại
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
