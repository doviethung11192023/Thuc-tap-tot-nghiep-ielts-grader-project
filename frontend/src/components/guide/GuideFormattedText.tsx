"use client";

import React from "react";

const INLINE_TOKEN_RE = /(\*\*[^*\n]+\*\*|`[^`\n]+`|\*[^*\n]+\*)/g;

function renderInlineSpans(line: string): React.ReactNode[] {
  const parts = line.split(INLINE_TOKEN_RE);
  return parts.map((part, idx) => {
    if (!part) return null;
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-bold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code
          key={idx}
          className="rounded bg-amber-100/85 px-1 py-0.5 font-mono text-[11px] font-semibold text-amber-950"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return (
        <em key={idx} className="italic text-slate-800">
          {part.slice(1, -1)}
        </em>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export function GuideFormattedText({ text }: { text: string }) {
  const lines = text.split("\n");

  return (
    <div className="space-y-1.5 text-xs leading-relaxed text-slate-800 break-words">
      {lines.map((rawLine, idx) => {
        const trimmed = rawLine.trim();
        if (/^[-*•]$/.test(trimmed)) {
          return null;
        }
        if (!trimmed) {
          return <div key={idx} className="h-1" />;
        }

        const headingMatch = trimmed.match(/^(#{1,3})\s+(.+)$/);
        if (headingMatch) {
          return (
            <p key={idx} className="pt-0.5 text-[12.5px] font-extrabold text-[#7A1B1A]">
              {renderInlineSpans(headingMatch[2])}
            </p>
          );
        }

        const orderedMatch = trimmed.match(/^(\d+\.)\s+(.+)$/);
        if (orderedMatch) {
          return (
            <p key={idx} className="flex items-start gap-1.5">
              <span className="shrink-0 font-extrabold text-[#932120] tabular-nums">
                {orderedMatch[1]}
              </span>
              <span className="min-w-0 flex-1">{renderInlineSpans(orderedMatch[2])}</span>
            </p>
          );
        }

        if (/^[-*•]\s+/.test(trimmed)) {
          const content = trimmed.replace(/^[-*•]\s+/, "");
          return (
            <p
              key={idx}
              className="pl-3.5 relative before:content-['•'] before:absolute before:left-0.5 before:text-[#932120] before:font-bold"
            >
              {renderInlineSpans(content)}
            </p>
          );
        }

        return <p key={idx}>{renderInlineSpans(trimmed)}</p>;
      })}
    </div>
  );
}
