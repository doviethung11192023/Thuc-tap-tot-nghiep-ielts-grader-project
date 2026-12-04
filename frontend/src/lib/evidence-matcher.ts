/**
 * Tiện ích chuẩn hóa & so khớp dẫn chứng (Reading/Listening Result Detail):
 * - Cắt prefix tên người nói đầu câu an toàn (không cắt nhầm "at 10:30" hay "language: English").
 * - Chuẩn hóa Unicode, dấu ngoặc kép/đơn cong, gạch nối (kể cả khoảng trắng sau dấu gạch nối).
 * - Chấm điểm trùng lặp từ khóa > 3 ký tự (token overlap >= 0.6) và ánh xạ ngược vị trí gốc để highlight.
 */

const SPEAKER_PREFIX_RE = /^[A-Z][A-Za-z\s.'-]{0,24}:\s+/;
const QUOTE_OR_ZERO_WIDTH_RE = /[\u200b-\u200d\ufeff"'`“”‘’«»]/g;

export function stripSpeakerPrefix(str: string): string {
  return (str || "").trim().replace(SPEAKER_PREFIX_RE, "").trim();
}

export function normalizeForEvidenceMatch(str: string): string {
  return stripSpeakerPrefix(str)
    .normalize("NFKC")
    .replace(QUOTE_OR_ZERO_WIDTH_RE, "")
    .replace(/[\u2013\u2014]/g, "-")
    .replace(/-\s+/g, "-")
    .replace(/[.,!?;:()\[\]{}]/g, " ")
    .replace(/-/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

function significantTokens(normalized: string): string[] {
  return normalized.split(" ").filter((w) => w.length > 3);
}

function overlapScore(normA: string, normB: string): number {
  const toksA = Array.from(new Set(significantTokens(normA)));
  const toksB = new Set(significantTokens(normB));
  if (toksA.length < 2 || toksB.size < 2) return 0;
  let hits = 0;
  for (const t of toksA) {
    if (toksB.has(t)) hits += 1;
  }
  const denom = Math.min(toksA.length, toksB.size);
  return hits / denom;
}

/** Chấm điểm khớp giữa một utterance/đoạn văn với câu dẫn chứng (0..1). */
export function scoreEvidenceMatch(candidateText: string, evidenceText: string): number {
  const cleanCand = normalizeForEvidenceMatch(candidateText);
  const cleanEv = normalizeForEvidenceMatch(evidenceText);
  if (!cleanCand || !cleanEv) return 0;

  if (cleanCand.includes(cleanEv)) return 1.0;

  // Chỉ cho phép reverse containment nếu utterance đủ dài (>= 18 ký tự & >= 4 từ) để tránh "Good."/"Yes." cướp vị trí
  if (cleanCand.length >= 18 && cleanCand.split(" ").length >= 4 && cleanEv.includes(cleanCand)) {
    return 0.95;
  }

  // So sánh từng câu trong utterance với từng câu (hoặc toàn bộ) evidence
  const candSentences = candidateText
    .split(/(?<=[.!?])\s+/)
    .map((s) => normalizeForEvidenceMatch(s))
    .filter((s) => s.split(" ").length >= 4);
  const evSentences = evidenceText
    .split(/(?<=[.!?])\s+/)
    .map((s) => normalizeForEvidenceMatch(s))
    .filter((s) => s.split(" ").length >= 4);

  const candPool = candSentences.length > 0 ? candSentences : [cleanCand];
  const evPool = evSentences.length > 0 ? evSentences : [cleanEv];

  let best = 0;
  for (const cs of candPool) {
    for (const es of evPool) {
      if (cs.includes(es)) return 1.0;
      if (cs.length >= 18 && cs.split(" ").length >= 4 && es.includes(cs)) {
        best = Math.max(best, 0.95);
        continue;
      }
      best = Math.max(best, overlapScore(cs, es));
    }
  }
  return best;
}

export function isEvidenceMatch(candidateText: string, evidenceText: string, threshold = 0.6): boolean {
  return scoreEvidenceMatch(candidateText, evidenceText) >= threshold;
}

export function findBestUtterance<T extends { text: string; start_seconds?: number }>(
  utterances: T[] | undefined,
  evidenceText?: string | null,
  threshold = 0.6
): T | null {
  if (!utterances || utterances.length === 0 || !evidenceText?.trim()) return null;
  let bestItem: T | null = null;
  let bestScore = threshold - 1e-6;
  for (const u of utterances) {
    const score = scoreEvidenceMatch(u.text, evidenceText);
    if (score > bestScore) {
      bestScore = score;
      bestItem = u;
      if (score >= 1.0) break;
    }
  }
  return bestItem;
}

/**
 * Xây chuỗi chuẩn hóa kèm bảng ánh xạ từ index chuẩn hóa -> index ký tự gốc trong rawText,
 * giúp highlight chính xác ngay cả khi rawText khác dấu ngoặc kép hoặc có khoảng trắng sau dấu gạch nối.
 */
function buildNormalizedCharMap(rawText: string): { norm: string; toOrig: number[] } {
  const chars: string[] = [];
  const toOrig: number[] = [];
  let prevSpace = true;

  for (let i = 0; i < rawText.length; i += 1) {
    let ch = rawText[i];
    if (ch === "\u2019" || ch === "\u2018" || ch === "\u201c" || ch === "\u201d" || ch === "'" || ch === '"' || ch === "`" || ch === "«" || ch === "»") {
      continue;
    }
    if (ch === "\u2013" || ch === "\u2014" || ch === "-") {
      ch = " ";
    } else if (/[.,!?;:()\[\]{}\s]/.test(ch)) {
      ch = " ";
    } else {
      ch = ch.toLowerCase();
    }

    if (ch === " ") {
      if (!prevSpace) {
        chars.push(" ");
        toOrig.push(i);
        prevSpace = true;
      }
    } else {
      chars.push(ch);
      toOrig.push(i);
      prevSpace = false;
    }
  }

  if (chars.length > 0 && chars[chars.length - 1] === " ") {
    chars.pop();
    toOrig.pop();
  }
  return { norm: chars.join(""), toOrig };
}

function findNormalizedSpan(rawText: string, needle: string): { start: number; end: number } | null {
  const cleanNeedle = normalizeForEvidenceMatch(needle);
  if (!cleanNeedle || cleanNeedle.length < 4) return null;
  const { norm, toOrig } = buildNormalizedCharMap(rawText);
  const idx = norm.indexOf(cleanNeedle);
  if (idx === -1) return null;
  const start = toOrig[idx];
  const lastIdx = idx + cleanNeedle.length - 1;
  const end = (toOrig[lastIdx] ?? start) + 1;
  return { start, end };
}

/** Tìm vị trí [start, end] tốt nhất trong rawText để bôi sáng bằng <mark>. */
export function findHighlightSpan(rawText: string, evidenceText: string): { start: number; end: number } | null {
  if (!rawText || !evidenceText?.trim()) return null;
  const target = stripSpeakerPrefix(evidenceText).replace(/^["'“”‘’«»]+|["'“”‘’«»]+$/g, "").trim();
  if (!target || target.length < 4) return null;

  // 1. Thử khớp chuẩn hóa toàn bộ (bao gồm khác dấu ngoặc hoặc "super- high-quality")
  const fullSpan = findNormalizedSpan(rawText, target);
  if (fullSpan) return fullSpan;

  // 2. Thử từng câu con của target (nếu target dài > 25 ký tự)
  if (target.length > 25) {
    const chunks = target
      .split(/(?<=[.!?])\s+/)
      .map((c) => c.trim())
      .filter((c) => c.length > 15);
    for (const chunk of chunks) {
      const span = findNormalizedSpan(rawText, chunk);
      if (span) return span;
    }
  }

  // 3. Thử câu trong rawText có điểm token overlap >= 0.6 cao nhất
  const sentMatches = Array.from(rawText.matchAll(/[^.!?\n]+[.!?]?/g));
  let bestSpan: { start: number; end: number } | null = null;
  let bestScore = 0.599;
  const evNorm = normalizeForEvidenceMatch(target);

  for (const m of sentMatches) {
    const sent = m[0]?.trim();
    const mIdx = m.index ?? 0;
    if (!sent || sent.length < 15) continue;
    const sentNorm = normalizeForEvidenceMatch(sent);
    const sc = overlapScore(sentNorm, evNorm);
    if (sc > bestScore) {
      bestScore = sc;
      const offsetInMatch = m[0].indexOf(sent);
      bestSpan = { start: mIdx + offsetInMatch, end: mIdx + offsetInMatch + sent.length };
    }
  }
  return bestSpan;
}
