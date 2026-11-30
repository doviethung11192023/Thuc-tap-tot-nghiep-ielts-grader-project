"use client";

import React, { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Check, EyeOff, Loader2, Pin } from "lucide-react";
import { toast } from "sonner";
import { AchievementBadgeIcon } from "@/components/learning-profile/AchievementBadgeIcon";
import { BADGE_TIER_STYLE } from "@/lib/badge-assets";
import { updateEquippedBadge } from "@/services/learning-profile";
import type { EquippedBadgeSummary, LearnerBadgeItem, LearnerBadgesData } from "@/types/learning-profile";

interface BadgeQuickPickerPopoverProps {
  badges: LearnerBadgesData;
  onBadgesUpdated?: (next: LearnerBadgesData) => void;
}

export function BadgeQuickPickerPopover({ badges, onBadgesUpdated }: BadgeQuickPickerPopoverProps) {
  const [open, setOpen] = useState(false);
  const [savingId, setSavingId] = useState<string | null>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const queryClient = useQueryClient();

  const unlockedBadges = badges.badges.filter((b: LearnerBadgeItem) => b.unlocked);
  const equipped = badges.equipped_badge || null;

  useEffect(() => {
    if (!open) return;
    const onDocClick = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (unlockedBadges.length === 0) return null;

  const handleSelect = async (badgeId: string | null) => {
    const key = badgeId ?? "none";
    setSavingId(key);
    try {
      const res = await updateEquippedBadge(badgeId);
      const nextEquipped: EquippedBadgeSummary | null = res.equipped_badge;
      onBadgesUpdated?.({
        ...badges,
        equipped_badge_id: res.equipped_badge_id,
        equipped_badge: nextEquipped,
      });
      await queryClient.invalidateQueries({ queryKey: ["student-streak-summary"] });
      toast.success(
        nextEquipped ? `Đã ghim huy hiệu: ${nextEquipped.title}` : "Đã ẩn huy hiệu cạnh tên"
      );
      setOpen(false);
    } catch {
      toast.error("Không thể cập nhật huy hiệu hiển thị");
    } finally {
      setSavingId(null);
    }
  };

  return (
    <div ref={wrapRef} className="relative mt-2.5">
      <button
        type="button"
        data-testid="profile-badge-picker-trigger"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full border border-zinc-200 bg-zinc-50 hover:bg-zinc-100 text-xs font-bold text-zinc-700 transition-colors cursor-pointer"
      >
        <Pin className="w-3 h-3 text-[#932120]" />
        <span>{equipped ? "Đổi huy hiệu cạnh tên" : "Chọn huy hiệu cạnh tên"}</span>
      </button>

      {open && (
        <div
          role="dialog"
          aria-label="Chọn huy hiệu hiển thị cạnh tên"
          className="absolute left-1/2 -translate-x-1/2 mt-2 w-72 rounded-2xl bg-white border border-zinc-200 shadow-2xl p-2.5 text-left z-40 space-y-1"
        >
          <p className="px-2 py-1 text-[11px] font-extrabold uppercase tracking-wider text-zinc-500">
            Huy hiệu đã mở khóa ({unlockedBadges.length})
          </p>
          <div className="max-h-60 overflow-y-auto space-y-1">
            {unlockedBadges.map((b) => {
              const active = equipped?.id === b.id;
              const tier = BADGE_TIER_STYLE[b.tier as "bronze" | "silver" | "gold"];
              const busy = savingId === b.id;
              return (
                <button
                  key={b.id}
                  type="button"
                  disabled={savingId !== null}
                  onClick={() => handleSelect(b.id)}
                  className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-xl text-xs transition-colors cursor-pointer ${
                    active
                      ? "bg-red-50/90 border border-red-200 text-[#932120] font-bold"
                      : "hover:bg-zinc-50 text-zinc-800 border border-transparent font-medium"
                  }`}
                >
                  <AchievementBadgeIcon badgeId={b.id} size={24} surface="light" />
                  <div className="flex-1 min-w-0">
                    <div className="truncate">{b.title}</div>
                    {tier && <div className="text-[10px] text-zinc-500">Hạng {tier.label}</div>}
                  </div>
                  {busy ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin text-[#932120] shrink-0" />
                  ) : active ? (
                    <Check className="w-4 h-4 text-[#932120] shrink-0" />
                  ) : null}
                </button>
              );
            })}
          </div>
          {equipped && (
            <button
              type="button"
              disabled={savingId !== null}
              onClick={() => handleSelect(null)}
              className="w-full flex items-center justify-center gap-1.5 mt-1 pt-2 border-t border-zinc-100 py-1.5 text-xs font-semibold text-zinc-600 hover:text-zinc-900 rounded-lg hover:bg-zinc-50 transition-colors cursor-pointer"
            >
              {savingId === "none" ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <EyeOff className="w-3.5 h-3.5" />
              )}
              <span>Ẩn huy hiệu cạnh tên</span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}
