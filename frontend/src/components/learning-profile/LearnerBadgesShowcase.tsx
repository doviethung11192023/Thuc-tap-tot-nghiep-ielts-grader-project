// Lucian UX/UI Prompt #386 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#386
"use client";

import React, { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Medal, Flame, Target, TrendingUp } from "lucide-react";
import { useReducedMotion } from "motion/react";
import { toast } from "sonner";
import { BlurFadeCard, SpotlightCard } from "@/components/motion";
import { updateEquippedBadge } from "@/services/learning-profile";
import type { LearnerBadgesData, LearnerBadgeItem } from "@/types/learning-profile";
import { BadgeShowcaseCard } from "./BadgeShowcaseCard";

const PILLARS: Array<{ key: string; title: string; icon: React.ReactNode }> = [
  { key: "streak", title: "Kiên trì (Streak)", icon: <Flame className="w-4 h-4 text-[#932120]" /> },
  { key: "mastery", title: "Chinh phục Kỹ năng", icon: <Target className="w-4 h-4 text-[#932120]" /> },
  { key: "breakthrough", title: "Bứt phá Band", icon: <TrendingUp className="w-4 h-4 text-[#932120]" /> },
];

interface LearnerBadgesShowcaseProps {
  badges?: LearnerBadgesData;
  onEquipChange?: () => void;
}

export function LearnerBadgesShowcase({ badges, onEquipChange }: LearnerBadgesShowcaseProps) {
  const [flippedIds, setFlippedIds] = useState<Record<string, boolean>>({});
  const [equippingId, setEquippingId] = useState<string | null>(null);
  const prefersReduced = Boolean(useReducedMotion());
  const queryClient = useQueryClient();

  if (!badges) return null;
  const { summary, badges: items, equipped_badge: equippedBadge } = badges;

  const toggleFlip = (id: string) => {
    setFlippedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleEquipToggle = async (badge: LearnerBadgeItem, isCurrentlyEquipped: boolean) => {
    setEquippingId(badge.id);
    try {
      const targetId = isCurrentlyEquipped ? null : badge.id;
      const res = await updateEquippedBadge(targetId);
      await queryClient.invalidateQueries({ queryKey: ["student-streak-summary"] });
      toast.success(
        res.message ||
          (isCurrentlyEquipped ? "Đã ẩn huy hiệu cạnh tên" : `Đã ghim huy hiệu: ${badge.title}`)
      );
      onEquipChange?.();
    } catch {
      toast.error("Không thể cập nhật huy hiệu hiển thị cạnh tên");
    } finally {
      setEquippingId(null);
    }
  };

  return (
    <BlurFadeCard>
      <SpotlightCard
        tone="amber"
        className="bg-white rounded-2xl border border-zinc-200 p-5 shadow-xs space-y-5 overflow-hidden"
      >
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 relative z-10">
          <div>
            <h3 className="text-base font-black text-zinc-900 flex items-center gap-2">
              <Medal className="w-5 h-5 text-[#932120]" />
              Huy hiệu Thành tích 3 Tầng ({summary.unlocked_count}/{summary.total_count})
            </h3>
            <p className="text-xs text-zinc-500 mt-0.5">
              Chạm huy hiệu đã đạt để lật xem chi tiết hoặc bấm &ldquo;Ghim cạnh tên&rdquo; để hiển thị trên hồ sơ
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs font-bold flex-wrap">
            <span className="px-2.5 py-1 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
              Vàng: {summary.gold_count}
            </span>
            <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-800 border border-slate-300">
              Bạc: {summary.silver_count}
            </span>
            <span className="px-2.5 py-1 rounded-full bg-orange-50 text-orange-800 border border-orange-200">
              Đồng: {summary.bronze_count}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 relative z-10">
          {PILLARS.map((pillar, pillarIdx) => {
            const pItems = items.filter((b: LearnerBadgeItem) => b.pillar === pillar.key);
            return (
              <BlurFadeCard key={pillar.key} index={pillarIdx}>
                <div className="rounded-xl border border-zinc-200 bg-zinc-50/55 p-3.5 space-y-2.5 h-full">
                  <div className="flex items-center gap-2 text-xs font-extrabold uppercase tracking-wide text-zinc-800">
                    {pillar.icon}
                    <span>{pillar.title}</span>
                  </div>

                  {pItems.map((b) => (
                    <BadgeShowcaseCard
                      key={b.id}
                      badge={b}
                      pillarTitle={pillar.title}
                      isFlipped={Boolean(flippedIds[b.id])}
                      isEquipped={equippedBadge?.id === b.id}
                      isEquipping={equippingId === b.id}
                      prefersReduced={prefersReduced}
                      onToggleFlip={toggleFlip}
                      onEquipToggle={handleEquipToggle}
                    />
                  ))}
                </div>
              </BlurFadeCard>
            );
          })}
        </div>
      </SpotlightCard>
    </BlurFadeCard>
  );
}
