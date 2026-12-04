"use client";

import React, { useState } from "react";
import { Plus, Trash2, Upload, Link2, Check, Loader2, X } from "lucide-react";
import { RobotMascotLottie } from "@/components/exam/tutor/RobotMascotLottie";
import {
  deleteAdminMascot,
  importAdminMascotFile,
  importAdminMascotUrl,
  type AdminMascotItem,
} from "@/services/admin-guide";
import { extractApiErrorMessage } from "@/lib/api-error";

interface AdminMascotPickerCardProps {
  title?: string;
  mascotId: string;
  animationEnabled: boolean;
  speed: number;
  mascots: AdminMascotItem[];
  onSelectMascot: (id: string) => void;
  onToggleAnimation: (enabled: boolean) => void;
  onSpeedChange: (speed: number) => void;
  onMascotsChanged: () => Promise<void> | void;
}

export function AdminMascotPickerCard({
  title = "Nhân dạng linh vật (Lottie)",
  mascotId,
  animationEnabled,
  speed,
  mascots,
  onSelectMascot,
  onToggleAnimation,
  onSpeedChange,
  onMascotsChanged,
}: AdminMascotPickerCardProps) {
  const [importOpen, setImportOpen] = useState(false);
  const [importMode, setImportMode] = useState<"file" | "url">("file");
  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [previewData, setPreviewData] = useState<Record<string, unknown> | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selected = mascots.find((m) => m.id === mascotId) ?? mascots[0];

  const handleFilePick = async (f: File | null) => {
    setError(null);
    setFile(f);
    setPreviewData(null);
    if (!f) return;
    if (!name.trim()) {
      setName(f.name.replace(/\.json$/i, "").slice(0, 40));
    }
    try {
      const parsed = JSON.parse(await f.text()) as Record<string, unknown>;
      if (!parsed || !Array.isArray(parsed.layers)) {
        setError("File không đúng cấu trúc Lottie JSON.");
        return;
      }
      setPreviewData(parsed);
    } catch {
      setError("Không đọc được JSON hợp lệ từ file đã chọn.");
    }
  };

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (name.trim().length < 2) {
      setError("Vui lòng nhập tên nhân vật (>= 2 ký tự).");
      return;
    }
    setSubmitting(true);
    try {
      const created =
        importMode === "file" && file
          ? await importAdminMascotFile(name.trim(), file)
          : await importAdminMascotUrl(name.trim(), url.trim());
      await onMascotsChanged();
      onSelectMascot(created.id);
      setImportOpen(false);
      setName("");
      setUrl("");
      setFile(null);
      setPreviewData(null);
    } catch (err) {
      setError(extractApiErrorMessage(err, "Import nhân vật Lottie thất bại."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    setError(null);
    try {
      await deleteAdminMascot(id);
      await onMascotsChanged();
    } catch (err) {
      setError(extractApiErrorMessage(err, "Không thể xóa nhân vật đang được sử dụng."));
    }
  };

  return (
    <div className="rounded-2xl border border-zinc-200 bg-white p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-sm font-black text-zinc-900">{title}</h4>
          <p className="text-[11px] text-zinc-500">Chọn mẫu có sẵn hoặc import file Lottie (.json &lt;= 512 KB, 0 JS expression)</p>
        </div>
        <button
          type="button"
          onClick={() => { setImportOpen((v) => !v); setError(null); }}
          className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-bold text-amber-950 hover:bg-amber-100 cursor-pointer"
        >
          {importOpen ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
          <span>{importOpen ? "Đóng import" : "Import Lottie JSON"}</span>
        </button>
      </div>

      {error && <p className="rounded-xl bg-rose-50 border border-rose-200 px-3 py-2 text-xs font-semibold text-rose-700">{error}</p>}

      {importOpen && (
        <form onSubmit={(e) => void handleImport(e)} className="rounded-xl border border-amber-200 bg-amber-50/40 p-3.5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="inline-flex rounded-lg bg-white border border-zinc-200 p-0.5 text-[11px] font-bold">
              <button type="button" onClick={() => setImportMode("file")} className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-md cursor-pointer ${importMode === "file" ? "bg-[#932120] text-white" : "text-zinc-600"}`}>
                <Upload className="w-3 h-3" /> Upload .json
              </button>
              <button type="button" onClick={() => setImportMode("url")} className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-md cursor-pointer ${importMode === "url" ? "bg-[#932120] text-white" : "text-zinc-600"}`}>
                <Link2 className="w-3 h-3" /> Link LottieFiles
              </button>
            </div>
            {previewData && <RobotMascotLottie animationData={previewData} size={48} enabled />}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Tên nhân vật (vd: CyberOwl)" maxLength={60} className="rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs font-semibold text-zinc-900" />
            {importMode === "file" ? (
              <input type="file" accept=".json,application/json" onChange={(e) => void handleFilePick(e.target.files?.[0] ?? null)} className="rounded-xl border border-zinc-200 bg-white px-2.5 py-1.5 text-xs text-zinc-700" />
            ) : (
              <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://assets-v2.lottiefiles.com/..." className="rounded-xl border border-zinc-200 bg-white px-3 py-2 text-xs text-zinc-900" />
            )}
          </div>
          <div className="flex justify-end">
            <button type="submit" disabled={submitting} className="inline-flex items-center gap-1.5 rounded-xl bg-[#932120] px-4 py-2 text-xs font-bold text-white hover:bg-[#7a1a19] disabled:opacity-50 cursor-pointer">
              {submitting && <Loader2 className="w-3.5 h-3.5 animate-spin" />} Xác nhận Import
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-start">
        <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3 flex flex-col items-center gap-2.5">
          <RobotMascotLottie src={selected?.url} size={88} speed={speed} enabled={animationEnabled} />
          <p className="text-xs font-bold text-zinc-800 text-center truncate w-full">{selected?.name || "Chưa chọn"}</p>
          <label className="flex w-full items-center justify-between text-[11px] font-bold text-zinc-700 cursor-pointer">
            <span>Chuyển động Lottie</span>
            <input type="checkbox" checked={animationEnabled} onChange={(e) => onToggleAnimation(e.target.checked)} className="accent-[#932120]" />
          </label>
          <label className="w-full text-[11px] font-bold text-zinc-600">
            Tốc độ ({speed}x)
            <input type="range" min={0.5} max={2} step={0.05} value={speed} onChange={(e) => onSpeedChange(Number(e.target.value))} className="w-full accent-[#932120]" />
          </label>
        </div>

        <div className="md:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-[260px] overflow-y-auto pr-1 custom-scrollbar">
          {mascots.map((m) => {
            const active = m.id === mascotId;
            return (
              <div
                key={m.id}
                className={`rounded-xl border p-2.5 flex items-center gap-2.5 transition-colors ${
                  active ? "border-[#932120] bg-rose-50/40" : "border-zinc-200 bg-white hover:border-zinc-300"
                }`}
              >
                <button type="button" onClick={() => onSelectMascot(m.id)} className="flex items-center gap-2.5 min-w-0 flex-1 text-left cursor-pointer">
                  <div className="rounded-lg bg-zinc-50 border border-zinc-100 p-1 shrink-0">
                    <RobotMascotLottie src={m.url} size={38} enabled={active && animationEnabled} />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-bold text-zinc-900 truncate flex items-center gap-1">
                      <span className="truncate">{m.name}</span>
                      {active && <Check className="w-3.5 h-3.5 text-[#932120] shrink-0" />}
                    </p>
                    <p className="text-[10px] text-zinc-500">
                      {m.size_kb} KB · {m.layers}L {m.builtin ? "· Mặc định" : "· Đã import"}
                    </p>
                  </div>
                </button>
                {!m.builtin && !active && (
                  <button type="button" onClick={() => void handleDelete(m.id)} aria-label={`Xóa ${m.name}`} className="p-1.5 rounded-lg text-zinc-400 hover:bg-rose-50 hover:text-rose-600 cursor-pointer shrink-0">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
