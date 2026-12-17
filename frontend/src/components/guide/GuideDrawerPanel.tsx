"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AnimatePresence, m } from "motion/react";
import { Compass, GripHorizontal, MessageSquare, ScanEye, X } from "lucide-react";
import { RobotMascotLottie } from "@/components/exam/tutor/RobotMascotLottie";
import { useDraggablePosition } from "@/components/exam/tutor/useDraggablePosition";
import { MobileDrawer } from "@/components/ui/mobile-drawer";
import { useSiteGuideStore } from "@/stores/site-guide-store";
import { GuideQuestsTab } from "./GuideQuestsTab";
import { GuideXRayTab } from "./GuideXRayTab";
import { GuideAskTab } from "./GuideAskTab";
import type { SiteGuidePublicConfig } from "@/hooks/useSiteGuideConfig";
import type { GuideRole, GuideRolePack, GuideTab } from "@/types/site-guide";

interface GuideDrawerPanelProps {
  role: GuideRole;
  pack: GuideRolePack;
  currentPath: string;
  guideConfig?: SiteGuidePublicConfig;
}

const PANEL_W = 392;
const PANEL_MAX_H = 640;
const PANEL_MARGIN = 20;

const TABS: { id: GuideTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "quests", label: "Hành trình", icon: Compass },
  { id: "xray", label: "Soi luật", icon: ScanEye },
  { id: "ask", label: "Hỏi AI", icon: MessageSquare },
];

export function GuideDrawerPanel({ role, pack, currentPath, guideConfig }: GuideDrawerPanelProps) {
  const open = useSiteGuideStore((s) => s.open);
  const setOpen = useSiteGuideStore((s) => s.setOpen);
  const activeTab = useSiteGuideStore((s) => s.activeTab);
  const setActiveTab = useSiteGuideStore((s) => s.setActiveTab);

  const [isMobile, setIsMobile] = useState(false);
  // Chiều cao thật của khung = min(640px, 82% màn hình): hook kéo thả cần nó để giữ khung trong màn hình
  const [panelH, setPanelH] = useState(PANEL_MAX_H);

  useEffect(() => {
    const update = () => setPanelH(Math.min(PANEL_MAX_H, Math.round(window.innerHeight * 0.82)));
    update();
    window.addEventListener("resize", update);
    return () => window.removeEventListener("resize", update);
  }, []);

  // Mặc định mở ở góc dưới bên trái (bên phải hay che thông tin trang); kéo thanh tiêu đề để di chuyển
  const getDefaultPanelPos = useCallback(
    (_vw: number, vh: number) => ({ x: PANEL_MARGIN, y: Math.max(PANEL_MARGIN, vh - panelH - PANEL_MARGIN) }),
    [panelH]
  );
  const panelDrag = useDraggablePosition({
    storageKey: "moonlab_guide_panel_pos_v1",
    width: PANEL_W,
    height: panelH,
    margin: 12,
    getDefaultPos: getDefaultPanelPos,
  });

  useEffect(() => {
    const mq = window.matchMedia("(max-width: 639px)");
    const update = () => setIsMobile(mq.matches);
    update();
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    if (!open || isMobile) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopImmediatePropagation();
        setOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown, { capture: true });
    return () => window.removeEventListener("keydown", onKeyDown, { capture: true });
  }, [open, isMobile, setOpen]);

  const displayName = guideConfig?.bot_name || pack.title;
  const badgeText = guideConfig?.badge_label || "Hướng dẫn";
  const mascotUrl = guideConfig?.mascot_url || "/animations/site-guide-scifi-ai.json";
  const mascotAnim = guideConfig?.mascot_animation_enabled ?? true;
  const mascotSpeed = guideConfig?.mascot_speed ?? 0.85;

  const bodyContent = (
    <div className="flex flex-col flex-1 min-h-0 h-full">
      <div
        role="tablist"
        aria-label={`Chức năng ${displayName}`}
        className="grid grid-cols-3 gap-1 rounded-xl bg-slate-100 p-1 mb-3 shrink-0"
      >
        {TABS.map((t) => {
          const Icon = t.icon;
          const active = activeTab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setActiveTab(t.id)}
              className={`inline-flex min-h-[40px] items-center justify-center gap-1 rounded-lg px-2 text-xs font-bold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#932120] ${
                active ? "bg-white text-[#932120] shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <Icon className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">{t.label}</span>
            </button>
          );
        })}
      </div>

      {activeTab === "ask" ? (
        <div className="flex-1 min-h-0 flex flex-col overflow-hidden">
          <GuideAskTab
            role={role}
            pack={pack}
            currentPath={currentPath}
            botName={displayName}
            welcomeMessage={role === "student" ? guideConfig?.welcome_message : undefined}
            quickPromptsOverride={role === "student" ? guideConfig?.quick_prompts_student : undefined}
          />
        </div>
      ) : (
        <div className="flex-1 min-h-0 overflow-y-auto pr-0.5 custom-scrollbar">
          {activeTab === "quests" && <GuideQuestsTab role={role} pack={pack} />}
          {activeTab === "xray" && <GuideXRayTab role={role} pack={pack} />}
        </div>
      )}
    </div>
  );

  if (isMobile) {
    return (
      <MobileDrawer
        open={open}
        onOpenChange={setOpen}
        direction="bottom"
        title={`${displayName} · ${badgeText}`}
        description={pack.subtitle}
      >
        {bodyContent}
      </MobileDrawer>
    );
  }

  return (
    <AnimatePresence>
      {open && (
        <m.aside
          data-guide-ui="true"
          role="dialog"
          aria-label={displayName}
          initial={{ opacity: 0, y: 18, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 14, scale: 0.97 }}
          transition={{ duration: 0.18 }}
          // Vị trí bằng left/top (không dùng transform: motion đang điều khiển transform cho hiệu ứng mở/đóng)
          style={panelDrag.pos ? { left: panelDrag.pos.x, top: panelDrag.pos.y } : { left: PANEL_MARGIN, bottom: PANEL_MARGIN }}
          className={`fixed z-[105] flex h-[min(640px,82vh)] w-[392px] max-w-[calc(100vw-24px)] flex-col overflow-hidden rounded-2xl border border-[#932120]/20 bg-[#FFFDFB] shadow-2xl ${
            panelDrag.dragging ? "select-none ring-2 ring-[#932120]/40" : ""
          }`}
        >
          <div
            {...panelDrag.dragHandlers}
            title="Kéo để di chuyển khung"
            className={`flex items-center justify-between gap-2 border-b border-amber-200/80 bg-gradient-to-r from-[#932120] to-[#7A1B1A] px-3.5 py-2.5 text-white shrink-0 touch-none select-none ${
              panelDrag.dragging ? "cursor-grabbing" : "cursor-grab"
            }`}
          >
            <div className="flex items-center gap-2 min-w-0">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-amber-100/95 shadow-inner overflow-hidden">
                <RobotMascotLottie src={mascotUrl} size={42} speed={mascotSpeed} enabled={open && mascotAnim} />
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-1.5">
                  <span className="text-sm font-extrabold truncate">{displayName}</span>
                  {badgeText && (
                    <span className="rounded-full bg-amber-200 px-1.5 py-0.5 text-[10px] font-bold text-amber-950 shrink-0">
                      {badgeText}
                    </span>
                  )}
                </div>
                <p className="text-[11px] text-amber-100/90 truncate">{pack.subtitle}</p>
              </div>
            </div>
            <GripHorizontal className="ml-auto h-4 w-4 text-amber-200/80 shrink-0" aria-hidden="true" />
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Đóng bảng hướng dẫn"
              className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-white/90 hover:bg-white/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex-1 overflow-hidden p-3.5 flex flex-col">{bodyContent}</div>
        </m.aside>
      )}
    </AnimatePresence>
  );
}
