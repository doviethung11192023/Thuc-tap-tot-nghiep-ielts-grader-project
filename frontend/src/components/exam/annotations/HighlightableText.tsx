"use client";

import React from "react";
import { StickyNote } from "lucide-react";
import {
  buildHighlightSegments,
  HIGHLIGHT_COLOR_MAP,
  type ExamAnnotation,
} from "@/lib/highlight-segments";
import {
  EMPTY_SCOPE_ANNOTATIONS,
  useExamAnnotationsStore,
} from "@/stores/exam-annotations-store";

interface HighlightableTextProps {
  scopeId: string;
  scopeLabel?: string;
  text: string;
  evidenceQuote?: string | null;
  className?: string;
}

export const HighlightableText = React.memo(function HighlightableText({
  scopeId,
  scopeLabel,
  text,
  evidenceQuote,
  className = "",
}: HighlightableTextProps) {
  const annotations = useExamAnnotationsStore(
    (s) => s.byScope[scopeId] ?? EMPTY_SCOPE_ANNOTATIONS
  );
  const openEditTarget = useExamAnnotationsStore((s) => s.openEditTarget);

  if (!text) return null;

  const hasDecorations = annotations.length > 0 || Boolean(evidenceQuote?.trim());
  if (!hasDecorations) {
    return (
      <span data-hl-scope={scopeId} data-hl-label={scopeLabel} className={className || undefined}>
        {text}
      </span>
    );
  }

  const segments = buildHighlightSegments(text, annotations, evidenceQuote);
  const lastSegIdxByAnnId = new Map<string, number>();
  segments.forEach((seg, idx) => {
    if (seg.annotation) {
      lastSegIdxByAnnId.set(seg.annotation.id, idx);
    }
  });

  const handleMarkClick = (e: React.MouseEvent<HTMLElement>, ann: ExamAnnotation) => {
    if (typeof window !== "undefined") {
      const sel = window.getSelection();
      if (sel && !sel.isCollapsed && sel.toString().trim().length > 0) {
        return;
      }
    }
    e.stopPropagation();
    const r = e.currentTarget.getBoundingClientRect();
    openEditTarget({
      annotationId: ann.id,
      rect: { left: r.left, top: r.top, right: r.right, bottom: r.bottom },
    });
  };

  return (
    <span data-hl-scope={scopeId} data-hl-label={scopeLabel} className={className || undefined}>
      {segments.map((seg, idx) => {
        const ann = seg.annotation;
        if (!ann && !seg.isAiEvidence) {
          return <React.Fragment key={seg.start}>{seg.text}</React.Fragment>;
        }
        if (!ann && seg.isAiEvidence) {
          return (
            <mark
              key={seg.start}
              className="bg-amber-300 font-semibold px-0.5 rounded text-zinc-900"
            >
              {seg.text}
            </mark>
          );
        }

        const colorMeta = HIGHLIGHT_COLOR_MAP[ann!.color] || HIGHLIGHT_COLOR_MAP.yellow;
        const hasNote = Boolean(ann!.note?.trim());
        const showNoteBadge = hasNote && lastSegIdxByAnnId.get(ann!.id) === idx;

        return (
          <mark
            key={`${seg.start}-${ann!.id}`}
            data-hl-id={ann!.id}
            onClick={(e) => handleMarkClick(e, ann!)}
            title={hasNote ? `Ghi chú: ${ann!.note}` : "Bấm để đổi màu, thêm ghi chú hoặc xóa"}
            className={`${colorMeta.markClass} rounded-[3px] px-[1px] transition-colors cursor-pointer ${
              seg.isAiEvidence ? "ring-2 ring-amber-400" : ""
            } ${hasNote ? "border-b-2 border-dashed border-zinc-800/65" : ""}`}
          >
            {seg.text}
            {showNoteBadge && (
              <span
                data-hl-ignore="true"
                aria-label="Có ghi chú"
                className="inline-flex items-center ml-0.5 align-middle select-none pointer-events-none"
              >
                <StickyNote className="w-3 h-3 text-zinc-700" />
              </span>
            )}
          </mark>
        );
      })}
    </span>
  );
});
