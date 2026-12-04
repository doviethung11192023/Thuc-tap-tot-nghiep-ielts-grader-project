"use client";

import React, { useEffect, useRef, useState } from "react";
import { Check, StickyNote, Trash2, X } from "lucide-react";
import { HIGHLIGHT_COLOR_LIST, type HighlightColor } from "@/lib/highlight-segments";
import { useExamAnnotationsStore } from "@/stores/exam-annotations-store";
import {
  extractSelectionRanges,
  type SelectionExtraction,
} from "./selection-range-helper";

interface AnnotationToolbarPopoverProps {
  rootRef: React.RefObject<HTMLDivElement | null>;
}

function computePopoverCoords(
  rect: { left: number; top: number; right: number; bottom: number },
  popoverWidth: number,
  isEditingNote: boolean
) {
  if (typeof window === "undefined") return { left: 16, top: 80 };
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const isCoarse = window.matchMedia?.("(pointer: coarse)")?.matches ?? false;
  const centerX = (rect.left + rect.right) / 2;
  const left = Math.max(12, Math.min(vw - popoverWidth - 12, centerX - popoverWidth / 2));

  const estHeight = isEditingNote ? 185 : 52;
  const preferBelow = isCoarse || rect.top < estHeight + 24;
  let top = preferBelow ? rect.bottom + 10 : rect.top - estHeight - 8;
  top = Math.max(62, Math.min(vh - estHeight - 16, top));
  return { left, top };
}

export function AnnotationToolbarPopover({ rootRef }: AnnotationToolbarPopoverProps) {
  const [selectionDraft, setSelectionDraft] = useState<SelectionExtraction | null>(null);
  const noteTextareaRef = useRef<HTMLTextAreaElement | null>(null);
  const editTarget = useExamAnnotationsStore((s) => s.editTarget);
  const editItem = useExamAnnotationsStore((s) =>
    s.editTarget ? s.annotationsById[s.editTarget.annotationId] ?? null : null
  );
  const addAnnotations = useExamAnnotationsStore((s) => s.addAnnotations);
  const updateAnnotation = useExamAnnotationsStore((s) => s.updateAnnotation);
  const removeAnnotation = useExamAnnotationsStore((s) => s.removeAnnotation);
  const openEditTarget = useExamAnnotationsStore((s) => s.openEditTarget);
  const closeEditTarget = useExamAnnotationsStore((s) => s.closeEditTarget);

  useEffect(() => {
    const rootEl = rootRef.current;
    if (!rootEl) return;

    const handleSelectionInspect = () => {
      window.requestAnimationFrame(() => {
        const extracted = extractSelectionRanges(rootEl);
        if (extracted) {
          closeEditTarget();
          setSelectionDraft(extracted);
        }
      });
    };

    const handleDocPointerDown = (e: PointerEvent) => {
      const target = e.target as HTMLElement | null;
      if (target?.closest("[data-hl-toolbar='true']")) return;
      setSelectionDraft(null);
      if (!target?.closest("mark[data-hl-id]")) {
        closeEditTarget();
      }
    };

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setSelectionDraft(null);
        closeEditTarget();
      }
    };

    rootEl.addEventListener("mouseup", handleSelectionInspect);
    rootEl.addEventListener("touchend", handleSelectionInspect);
    rootEl.addEventListener("keyup", handleSelectionInspect);
    document.addEventListener("pointerdown", handleDocPointerDown);
    document.addEventListener("keydown", handleKeyDown);

    return () => {
      rootEl.removeEventListener("mouseup", handleSelectionInspect);
      rootEl.removeEventListener("touchend", handleSelectionInspect);
      rootEl.removeEventListener("keyup", handleSelectionInspect);
      document.removeEventListener("pointerdown", handleDocPointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [rootRef, closeEditTarget]);

  const applyNewHighlight = (color: HighlightColor, openNoteEditor = false) => {
    if (!selectionDraft) return;
    const { createdIds } = addAnnotations(
      selectionDraft.ranges.map((r) => ({
        scopeId: r.scopeId,
        scopeLabel: r.scopeLabel,
        start: r.start,
        end: r.end,
        quote: r.quote,
        color,
      }))
    );
    const rect = selectionDraft.anchorRect;
    setSelectionDraft(null);
    if (typeof window !== "undefined") {
      window.getSelection()?.removeAllRanges();
    }
    if (openNoteEditor && createdIds[0]) {
      openEditTarget({ annotationId: createdIds[0], rect });
    }
  };

  if (editTarget && editItem) {
    const coords = computePopoverCoords(editTarget.rect, 296, true);
    return (
      <div
        key={editItem.id}
        data-hl-toolbar="true"
        role="dialog"
        aria-label="Chỉnh sửa highlight và ghi chú"
        style={{ left: coords.left, top: coords.top }}
        className="fixed z-[110] w-[296px] rounded-2xl border border-zinc-200 bg-white p-3 shadow-xl space-y-2.5"
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            {HIGHLIGHT_COLOR_LIST.map((c) => {
              const active = editItem.color === c.id;
              return (
                <button
                  key={c.id}
                  type="button"
                  aria-label={`Đổi sang màu ${c.label}`}
                  onClick={() => updateAnnotation(editItem.id, { color: c.id })}
                  className={`w-6 h-6 rounded-full border flex items-center justify-center transition-transform hover:scale-110 cursor-pointer ${c.swatchClass} ${
                    active ? "ring-2 ring-zinc-800 ring-offset-1" : ""
                  }`}
                >
                  {active && <Check className="w-3.5 h-3.5 text-zinc-900" />}
                </button>
              );
            })}
          </div>
          <div className="flex items-center gap-1">
            <button
              type="button"
              aria-label="Xóa highlight"
              title="Xóa highlight này"
              onClick={() => removeAnnotation(editItem.id)}
              className="p-1.5 rounded-lg text-zinc-500 hover:text-red-600 hover:bg-red-50 transition-colors cursor-pointer"
            >
              <Trash2 className="w-4 h-4" />
            </button>
            <button
              type="button"
              aria-label="Đóng"
              onClick={() => closeEditTarget()}
              className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-700 hover:bg-zinc-100 transition-colors cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <form
          key={`note-form-${editItem.id}-${editItem.note ?? ""}`}
          onSubmit={(e) => {
            e.preventDefault();
            updateAnnotation(editItem.id, { note: noteTextareaRef.current?.value ?? "" });
            closeEditTarget();
          }}
          className="space-y-2"
        >
          <textarea
            ref={noteTextareaRef}
            rows={2}
            autoFocus
            defaultValue={editItem.note || ""}
            maxLength={2000}
            placeholder="Thêm ghi chú cá nhân cho đoạn này..."
            className="w-full rounded-xl border border-zinc-200 bg-zinc-50 px-2.5 py-2 text-xs text-zinc-900 placeholder:text-zinc-400 focus:outline-none focus:border-[#932120] focus:bg-white resize-none"
          />
          <div className="flex items-center justify-end gap-1.5">
            <button
              type="button"
              onClick={() => closeEditTarget()}
              className="px-2.5 py-1 rounded-lg text-xs font-semibold text-zinc-600 hover:bg-zinc-100 cursor-pointer"
            >
              Đóng
            </button>
            <button
              type="submit"
              className="px-3 py-1 rounded-lg text-xs font-bold bg-[#932120] text-white hover:bg-[#7a1a19] cursor-pointer"
            >
              Lưu ghi chú
            </button>
          </div>
        </form>
      </div>
    );
  }

  if (!selectionDraft) return null;

  const coords = computePopoverCoords(selectionDraft.anchorRect, 268, false);

  return (
    <div
      data-hl-toolbar="true"
      role="toolbar"
      aria-label="Công cụ Highlight và Ghi chú"
      style={{ left: coords.left, top: coords.top }}
      className="fixed z-[110] inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-white px-2.5 py-1.5 shadow-xl"
    >
      {HIGHLIGHT_COLOR_LIST.map((c) => (
        <button
          key={c.id}
          type="button"
          onPointerDown={(e) => e.preventDefault()}
          onClick={() => applyNewHighlight(c.id, false)}
          aria-label={`Highlight màu ${c.label}`}
          title={`Highlight màu ${c.label}`}
          className={`w-6 h-6 rounded-full border transition-transform hover:scale-110 cursor-pointer ${c.swatchClass}`}
        />
      ))}
      <span aria-hidden="true" className="w-px h-4 bg-zinc-200 mx-0.5" />
      <button
        type="button"
        onPointerDown={(e) => e.preventDefault()}
        onClick={() => applyNewHighlight("yellow", true)}
        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-zinc-900 hover:bg-[#932120] text-white text-[11px] font-bold transition-colors whitespace-nowrap cursor-pointer"
      >
        <StickyNote className="w-3 h-3" />
        <span>Ghi chú</span>
      </button>
    </div>
  );
}
