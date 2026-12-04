"use client";

import React, { useMemo, useState } from "react";
import {
  FileText,
  Highlighter,
  MapPin,
  Pencil,
  StickyNote,
  Trash2,
  X,
} from "lucide-react";
import { HIGHLIGHT_COLOR_MAP, type ExamAnnotation } from "@/lib/highlight-segments";
import { useExamAnnotationsStore } from "@/stores/exam-annotations-store";

interface ExamNotesDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  onJumpToScope?: (scopeId: string) => void;
}

interface DisplayEntry {
  primaryId: string;
  scopeId: string;
  scopeLabel?: string;
  color: ExamAnnotation["color"];
  quote: string;
  note?: string;
  createdAt: number;
}

export function ExamNotesDrawer({ isOpen, onClose, onJumpToScope }: ExamNotesDrawerProps) {
  const [tab, setTab] = useState<"highlights" | "scratchpad">("highlights");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [noteInput, setNoteInput] = useState("");
  const [confirmClear, setConfirmClear] = useState(false);

  const orderedIds = useExamAnnotationsStore((s) => s.orderedIds);
  const annotationsById = useExamAnnotationsStore((s) => s.annotationsById);
  const scratchpad = useExamAnnotationsStore((s) => s.scratchpad);
  const updateAnnotation = useExamAnnotationsStore((s) => s.updateAnnotation);
  const removeAnnotation = useExamAnnotationsStore((s) => s.removeAnnotation);
  const clearAllHighlights = useExamAnnotationsStore((s) => s.clearAllHighlights);
  const setScratchpad = useExamAnnotationsStore((s) => s.setScratchpad);

  const entries = useMemo<DisplayEntry[]>(() => {
    const out: DisplayEntry[] = [];
    const seenGroups = new Set<string>();
    for (let i = orderedIds.length - 1; i >= 0; i--) {
      const ann = annotationsById[orderedIds[i]];
      if (!ann) continue;
      if (ann.groupId) {
        if (seenGroups.has(ann.groupId)) continue;
        seenGroups.add(ann.groupId);
        const members = orderedIds
          .map((id) => annotationsById[id])
          .filter((x): x is ExamAnnotation => Boolean(x && x.groupId === ann.groupId));
        out.push({
          primaryId: members[0].id,
          scopeId: members[0].scopeId,
          scopeLabel: members[0].scopeLabel,
          color: members[0].color,
          quote: members.map((m) => m.quote).join(" … "),
          note: members[0].note,
          createdAt: members[0].createdAt,
        });
      } else {
        out.push({
          primaryId: ann.id,
          scopeId: ann.scopeId,
          scopeLabel: ann.scopeLabel,
          color: ann.color,
          quote: ann.quote,
          note: ann.note,
          createdAt: ann.createdAt,
        });
      }
    }
    return out;
  }, [orderedIds, annotationsById]);

  if (!isOpen) return null;

  return (
    <>
      <div
        aria-hidden="true"
        onClick={onClose}
        className="fixed inset-0 bg-zinc-950/20 z-[85] xl:hidden"
      />
      <aside
        data-hl-drawer="true"
        aria-label="Ghi chú và Highlight bài làm"
        className="fixed right-0 top-14 bottom-0 z-[90] w-[350px] max-w-[94vw] sm:w-[390px] bg-white border-l border-zinc-200 shadow-2xl flex flex-col"
      >
        <div className="px-4 py-3 border-b border-zinc-200 bg-zinc-50/90 flex items-center justify-between gap-2 shrink-0">
          <div className="flex items-center gap-2">
            <span className="w-7 h-7 rounded-lg bg-[#932120]/10 text-[#932120] flex items-center justify-center">
              <StickyNote className="w-4 h-4" />
            </span>
            <div>
              <h3 className="text-sm font-bold text-zinc-900">Ghi chú & Highlight</h3>
              <p className="text-[11px] text-zinc-500">Lưu tự động trên trình duyệt cho bài làm này</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng bảng ghi chú"
            className="p-1.5 rounded-lg text-zinc-500 hover:bg-zinc-200/70 hover:text-zinc-900 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="px-4 pt-2.5 pb-2 border-b border-zinc-100 flex gap-1.5 shrink-0">
          <button
            type="button"
            onClick={() => setTab("highlights")}
            className={`flex-1 py-1.5 px-3 rounded-lg text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer transition-colors ${
              tab === "highlights"
                ? "bg-[#932120] text-white shadow-2xs"
                : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200"
            }`}
          >
            <Highlighter className="w-3.5 h-3.5" />
            <span>Highlight ({entries.length})</span>
          </button>
          <button
            type="button"
            onClick={() => setTab("scratchpad")}
            className={`flex-1 py-1.5 px-3 rounded-lg text-xs font-bold flex items-center justify-center gap-1.5 cursor-pointer transition-colors ${
              tab === "scratchpad"
                ? "bg-[#932120] text-white shadow-2xs"
                : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200"
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Giấy nháp</span>
          </button>
        </div>

        {tab === "highlights" ? (
          <div className="flex-1 overflow-y-auto p-4 space-y-3 custom-scrollbar">
            {entries.length === 0 ? (
              <div className="text-center py-12 px-4 space-y-2">
                <Highlighter className="w-9 h-9 text-zinc-300 mx-auto" />
                <p className="text-sm font-semibold text-zinc-700">Chưa có highlight nào</p>
                <p className="text-xs text-zinc-500 leading-relaxed">
                  Kéo chuột bôi đen bất kỳ đoạn văn, hướng dẫn hay câu hỏi nào để tô màu hoặc gắn ghi chú nhanh.
                </p>
              </div>
            ) : (
              entries.map((entry) => {
                const colorMeta = HIGHLIGHT_COLOR_MAP[entry.color] || HIGHLIGHT_COLOR_MAP.yellow;
                const isEditing = editingId === entry.primaryId;

                return (
                  <div
                    key={entry.primaryId}
                    className="rounded-xl border border-zinc-200 bg-white p-3 space-y-2 shadow-2xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 min-w-0">
                        <span className={`w-2.5 h-2.5 rounded-full shrink-0 ${colorMeta.dotClass}`} />
                        <span className="text-[11px] font-bold text-zinc-700 truncate">
                          {entry.scopeLabel || "Vùng đề thi"}
                        </span>
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        {onJumpToScope && (
                          <button
                            type="button"
                            onClick={() => onJumpToScope(entry.scopeId)}
                            title="Đi tới vị trí trên bài"
                            className="px-2 py-0.5 rounded-md bg-zinc-100 hover:bg-zinc-200 text-zinc-700 text-[11px] font-semibold inline-flex items-center gap-1 cursor-pointer"
                          >
                            <MapPin className="w-3 h-3 text-[#932120]" />
                            <span>Xem</span>
                          </button>
                        )}
                        <button
                          type="button"
                          aria-label="Sửa ghi chú"
                          onClick={() => {
                            if (isEditing) {
                              setEditingId(null);
                            } else {
                              setEditingId(entry.primaryId);
                              setNoteInput(entry.note || "");
                            }
                          }}
                          className="p-1 rounded-md text-zinc-400 hover:text-zinc-800 hover:bg-zinc-100 cursor-pointer"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          aria-label="Xóa highlight"
                          onClick={() => removeAnnotation(entry.primaryId)}
                          className="p-1 rounded-md text-zinc-400 hover:text-red-600 hover:bg-red-50 cursor-pointer"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>

                    <p
                      onClick={() => onJumpToScope?.(entry.scopeId)}
                      className={`text-xs text-zinc-800 leading-relaxed line-clamp-3 rounded-lg px-2.5 py-1.5 ${colorMeta.markClass} ${
                        onJumpToScope ? "cursor-pointer" : ""
                      }`}
                    >
                      “{entry.quote}”
                    </p>

                    {isEditing ? (
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          updateAnnotation(entry.primaryId, { note: noteInput });
                          setEditingId(null);
                        }}
                        className="space-y-1.5 pt-1"
                      >
                        <textarea
                          rows={2}
                          value={noteInput}
                          onChange={(e) => setNoteInput(e.target.value)}
                          maxLength={2000}
                          placeholder="Nhập ghi chú..."
                          className="w-full rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 py-1.5 text-xs text-zinc-900 focus:outline-none focus:border-[#932120] focus:bg-white resize-none"
                        />
                        <div className="flex justify-end gap-1.5">
                          <button
                            type="button"
                            onClick={() => setEditingId(null)}
                            className="px-2 py-1 text-[11px] font-semibold text-zinc-600 hover:bg-zinc-100 rounded-md cursor-pointer"
                          >
                            Hủy
                          </button>
                          <button
                            type="submit"
                            className="px-2.5 py-1 text-[11px] font-bold text-white bg-[#932120] hover:bg-[#7a1a19] rounded-md cursor-pointer"
                          >
                            Lưu
                          </button>
                        </div>
                      </form>
                    ) : entry.note ? (
                      <p className="text-xs text-zinc-700 bg-zinc-50 border border-zinc-200/80 rounded-lg px-2.5 py-1.5 whitespace-pre-wrap">
                        {entry.note}
                      </p>
                    ) : null}
                  </div>
                );
              })
            )}
          </div>
        ) : (
          <div className="flex-1 flex flex-col p-4 gap-3">
            <label htmlFor="exam-scratchpad" className="text-xs font-bold text-zinc-700">
              Nháp tự do (từ khóa, con số, dàn ý nghe/đọc)
            </label>
            <textarea
              id="exam-scratchpad"
              value={scratchpad}
              onChange={(e) => setScratchpad(e.target.value)}
              maxLength={10000}
              placeholder="Ghi nhanh từ khóa nghe được, số liệu, ngày tháng hoặc ý chính đoạn văn tại đây..."
              className="flex-1 w-full rounded-xl border border-zinc-200 bg-zinc-50/70 p-3 text-sm text-zinc-900 leading-relaxed focus:outline-none focus:border-[#932120] focus:bg-white resize-none"
            />
            <div className="flex items-center justify-between text-[11px] text-zinc-500">
              <span>{scratchpad.length}/10.000 ký tự</span>
              {scratchpad.length > 0 && (
                <button
                  type="button"
                  onClick={() => setScratchpad("")}
                  className="text-red-600 hover:underline font-semibold cursor-pointer"
                >
                  Xóa giấy nháp
                </button>
              )}
            </div>
          </div>
        )}

        {tab === "highlights" && entries.length > 0 && (
          <div className="p-3 border-t border-zinc-200 bg-zinc-50 flex items-center justify-between gap-2 shrink-0">
            {confirmClear ? (
              <>
                <span className="text-xs font-semibold text-red-700">Xóa toàn bộ {entries.length} highlight?</span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setConfirmClear(false)}
                    className="px-2.5 py-1 rounded-lg text-xs font-semibold text-zinc-600 hover:bg-zinc-200 cursor-pointer"
                  >
                    Hủy
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      clearAllHighlights();
                      setConfirmClear(false);
                    }}
                    className="px-2.5 py-1 rounded-lg text-xs font-bold text-white bg-red-600 hover:bg-red-700 cursor-pointer"
                  >
                    Xác nhận xóa
                  </button>
                </div>
              </>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmClear(true)}
                className="ml-auto inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-semibold text-red-600 hover:bg-red-50 cursor-pointer"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Xóa tất cả</span>
              </button>
            )}
          </div>
        )}
      </aside>
    </>
  );
}
