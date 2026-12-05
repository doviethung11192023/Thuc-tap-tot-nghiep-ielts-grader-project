"use client";

import React, { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { RotateCcw, Save } from "lucide-react";
import {
  getAdminGuideConfig,
  saveAdminGuideConfig,
  type AdminGuideConfig,
  type AdminMascotItem,
} from "@/services/admin-guide";
import { AdminMascotPickerCard } from "./AdminMascotPickerCard";
import { SITE_GUIDE_CONFIG_QUERY_KEY, notifySiteGuideConfigChanged } from "@/hooks/useSiteGuideConfig";
import type { GuideRole } from "@/types/site-guide";

interface Props {
  mascots: AdminMascotItem[];
  onMascotsChanged: () => Promise<void> | void;
  onToast: (msg: string) => void;
}

const ROLE_OPTIONS: { id: GuideRole; label: string }[] = [
  { id: "student", label: "Học viên (Student)" },
  { id: "expert", label: "Chuyên gia (Expert)" },
  { id: "admin", label: "Quản trị (Admin)" },
];

export function AdminSiteGuideConfigSection({ mascots, onMascotsChanged, onToast }: Props) {
  const queryClient = useQueryClient();
  const [draft, setDraft] = useState<AdminGuideConfig | null>(null);
  const [defaults, setDefaults] = useState<AdminGuideConfig | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    getAdminGuideConfig().then((res) => {
      if (!active) return;
      setDraft(res.config);
      setDefaults(res.defaults);
    });
    return () => {
      active = false;
    };
  }, []);

  if (!draft) {
    return <div className="p-6 text-center text-xs font-semibold text-zinc-500">Đang tải cấu hình MoonGuide AI...</div>;
  }

  const toggleRole = (r: GuideRole) => {
    const has = draft.enabled_roles.includes(r);
    const next = has ? draft.enabled_roles.filter((x) => x !== r) : [...draft.enabled_roles, r];
    if (next.length === 0) return;
    setDraft({ ...draft, enabled_roles: next });
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await saveAdminGuideConfig(draft);
      await queryClient.invalidateQueries({ queryKey: SITE_GUIDE_CONFIG_QUERY_KEY });
      notifySiteGuideConfigChanged();
      onToast("Đã lưu cấu hình Trợ lý Hướng dẫn toàn trang (áp dụng live ngay)!");
    } catch {
      onToast("Không thể lưu cấu hình MoonGuide AI — kiểm tra giá trị nhập.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-amber-200 bg-amber-50/60 px-4 py-3">
        <div>
          <h3 className="text-sm font-black text-zinc-900">Trợ lý Hướng dẫn toàn trang (Site Guide NPC)</h3>
          <p className="text-[11px] text-zinc-600">Tự ẩn trong phòng thi Practice/Mock & Placement để bảo toàn tính trung thực thi cử.</p>
        </div>
        <div className="flex items-center gap-2">
          {defaults && (
            <button type="button" onClick={() => setDraft(defaults)} className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs font-bold text-zinc-700 hover:bg-zinc-50 cursor-pointer">
              <RotateCcw className="w-3.5 h-3.5" /> Mặc định
            </button>
          )}
          <button type="button" onClick={() => void handleSave()} disabled={saving} className="inline-flex items-center gap-1.5 rounded-xl bg-[#932120] px-4 py-2 text-xs font-extrabold text-white hover:bg-[#7a1a19] disabled:opacity-50 cursor-pointer">
            <Save className="w-3.5 h-3.5" /> {saving ? "Đang lưu..." : "Lưu MoonGuide AI"}
          </button>
        </div>
      </div>

      <AdminMascotPickerCard
        title="Nhân dạng linh vật Site Guide (hiện góc phải màn hình Học viên)"
        mascotId={draft.mascot_id}
        animationEnabled={draft.mascot_animation_enabled}
        speed={draft.mascot_speed}
        mascots={mascots}
        onSelectMascot={(id) => setDraft({ ...draft, mascot_id: id })}
        onToggleAnimation={(v) => setDraft({ ...draft, mascot_animation_enabled: v })}
        onSpeedChange={(v) => setDraft({ ...draft, mascot_speed: v })}
        onMascotsChanged={onMascotsChanged}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-2xl border border-zinc-200 bg-white p-4 space-y-3">
          <label className="flex items-center justify-between p-3 rounded-xl bg-zinc-50 border border-zinc-200 cursor-pointer">
            <span className="text-xs font-extrabold text-zinc-900">Bật Trợ lý Hướng dẫn toàn trang</span>
            <input type="checkbox" checked={draft.enabled} onChange={(e) => setDraft({ ...draft, enabled: e.target.checked })} className="w-4 h-4 accent-[#932120]" />
          </label>
          <div className="flex flex-wrap gap-2">
            {ROLE_OPTIONS.map((r) => (
              <label key={r.id} className="inline-flex items-center gap-2 rounded-xl border border-zinc-200 px-3 py-1.5 text-xs font-bold text-zinc-800 cursor-pointer">
                <input type="checkbox" checked={draft.enabled_roles.includes(r.id)} onChange={() => toggleRole(r.id)} className="accent-[#932120]" />
                {r.label}
              </label>
            ))}
          </div>
          <div className="grid grid-cols-2 gap-3">
            <label className="text-xs font-bold text-zinc-600">
              Tên hiển thị
              <input value={draft.bot_name} maxLength={40} onChange={(e) => setDraft({ ...draft, bot_name: e.target.value })} className="mt-1 w-full rounded-xl border border-zinc-200 px-3 py-2 text-xs font-bold text-zinc-900" />
            </label>
            <label className="text-xs font-bold text-zinc-600">
              Nhãn huy hiệu (Badge)
              <input value={draft.badge_label} maxLength={24} onChange={(e) => setDraft({ ...draft, badge_label: e.target.value })} className="mt-1 w-full rounded-xl border border-zinc-200 px-3 py-2 text-xs font-bold text-zinc-900" />
            </label>
            <label className="text-xs font-bold text-zinc-600">
              Quota lượt / giờ (5–200)
              <input type="number" min={5} max={200} value={draft.hourly_quota} onChange={(e) => setDraft({ ...draft, hourly_quota: Number(e.target.value) })} className="mt-1 w-full rounded-xl border border-zinc-200 px-3 py-2 text-xs text-zinc-900" />
            </label>
            <label className="text-xs font-bold text-zinc-600">
              Số từ tối đa / lượt
              <input type="number" min={80} max={260} value={draft.max_response_words} onChange={(e) => setDraft({ ...draft, max_response_words: Number(e.target.value) })} className="mt-1 w-full rounded-xl border border-zinc-200 px-3 py-2 text-xs text-zinc-900" />
            </label>
          </div>
          <label className="block text-xs font-bold text-zinc-600">
            Lời chào mở đầu
            <textarea rows={2} value={draft.welcome_message} maxLength={400} onChange={(e) => setDraft({ ...draft, welcome_message: e.target.value })} className="mt-1 w-full rounded-xl border border-zinc-200 px-3 py-2 text-xs text-zinc-900" />
          </label>
        </div>

        <div className="rounded-2xl border border-zinc-200 bg-white p-4 space-y-3">
          <p className="text-xs font-black text-zinc-800">4 Câu hỏi gợi ý cho Học viên</p>
          {draft.quick_prompts_student.map((q, idx) => (
            <input
              key={idx}
              value={q}
              maxLength={160}
              onChange={(e) => {
                const next = [...draft.quick_prompts_student];
                next[idx] = e.target.value;
                setDraft({ ...draft, quick_prompts_student: next });
              }}
              className="w-full rounded-xl border border-zinc-200 px-3 py-2 text-xs text-zinc-900"
            />
          ))}
          <label className="block text-xs font-bold text-zinc-600">
            Chỉ thị bổ sung cho Trợ lý Hướng dẫn (tối đa 1200 ký tự)
            <textarea rows={3} maxLength={1200} value={draft.custom_system_instructions} onChange={(e) => setDraft({ ...draft, custom_system_instructions: e.target.value })} placeholder="VD: Luôn gợi ý Học viên hoàn thành Placement trước khi đặt mục tiêu..." className="mt-1 w-full rounded-xl border border-zinc-200 px-3 py-2 text-xs text-zinc-900" />
          </label>
        </div>
      </div>
    </div>
  );
}
