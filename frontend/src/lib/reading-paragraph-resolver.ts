import type { ParsedReadingParagraph } from "./exam-mapper-helpers";

export interface ResolvedParagraphTarget {
  key: string;
  matchedQuote: string;
}

const QUOTE_SNIPPET_RE = /["“]([^"”\n]{10,240})["”]/g;

function cleanQuoteSnippet(raw: string): string {
  return raw.replace(/[,;:.…\s]+$/g, "").trim();
}

function findMatchedSubstring(text: string, quoteHint?: string): string {
  const cleaned = cleanQuoteSnippet(quoteHint || "");
  if (cleaned.length < 10) return "";
  const lowText = text.toLowerCase();
  const fullIdx = lowText.indexOf(cleaned.toLowerCase());
  if (fullIdx !== -1) {
    return text.slice(fullIdx, fullIdx + cleaned.length);
  }
  const words = cleaned.split(/\s+/).filter(Boolean).slice(0, 5);
  if (words.length >= 4) {
    const prefix = words.join(" ");
    if (prefix.length >= 10) {
      const prefixIdx = lowText.indexOf(prefix.toLowerCase());
      if (prefixIdx !== -1) {
        return text.slice(prefixIdx, prefixIdx + prefix.length);
      }
    }
  }
  return "";
}

/** Extract the first quoted text snippet (>= 10 chars) from a MoonBot line containing [Đoạn X]. */
export function extractQuoteHint(line: string): string {
  if (!line) return "";
  QUOTE_SNIPPET_RE.lastIndex = 0;
  let m: RegExpExecArray | null;
  while ((m = QUOTE_SNIPPET_RE.exec(line)) !== null) {
    const cleaned = cleanQuoteSnippet(m[1] || "");
    if (cleaned.length >= 10) {
      return cleaned;
    }
  }
  return "";
}

/**
 * Resolve `[Đoạn A]` / `[Paragraph 2]` to the actual DOM paragraph key (`p.label || p.id`),
 * handling unlabelled passages (`p1, p2...`), leading epigraphs/titles, and quote matching.
 */
export function resolveTargetParagraphKey(
  paragraphs: ParsedReadingParagraph[] | undefined | null,
  target: string,
  quoteHint?: string
): ResolvedParagraphTarget | null {
  if (!Array.isArray(paragraphs) || paragraphs.length === 0) return null;
  const cleanTarget = (target || "").trim().toUpperCase();
  const getKey = (p: ParsedReadingParagraph) => p.label || p.id;

  // 1. Exact label / id match (explicitly labelled [A]..[H] or numeric p1, p2...)
  const exact = paragraphs.find((p) => {
    const labelUp = p.label?.toUpperCase();
    const idUp = p.id.toUpperCase();
    return (
      labelUp === cleanTarget ||
      idUp === cleanTarget ||
      (/^\d+$/.test(cleanTarget) && idUp === `P${cleanTarget}`)
    );
  });
  if (exact) {
    return {
      key: getKey(exact),
      matchedQuote: findMatchedSubstring(exact.text, quoteHint),
    };
  }

  // 2. Content-based quote search for unlabelled passages
  if (quoteHint) {
    for (const p of paragraphs) {
      const matchedQuote = findMatchedSubstring(p.text, quoteHint);
      if (matchedQuote) {
        return { key: getKey(p), matchedQuote };
      }
    }
  }

  // 3. Positional fallback for unlabelled passages (skip intro/epigraph at index 0)
  const bodyCandidates = paragraphs.filter(
    (p, idx) =>
      p.id !== "intro" &&
      !(idx === 0 && p.text.trim().length < 110 && paragraphs.length > 1)
  );
  const pool = bodyCandidates.length > 0 ? bodyCandidates : paragraphs;

  let posIdx = 0;
  if (/^[A-Z]$/.test(cleanTarget)) {
    posIdx = cleanTarget.charCodeAt(0) - 65;
  } else if (/^\d+$/.test(cleanTarget)) {
    posIdx = Math.max(0, parseInt(cleanTarget, 10) - 1);
  }
  const chosen = pool[Math.min(Math.max(0, posIdx), pool.length - 1)];
  return chosen
    ? { key: getKey(chosen), matchedQuote: findMatchedSubstring(chosen.text, quoteHint) }
    : null;
}
