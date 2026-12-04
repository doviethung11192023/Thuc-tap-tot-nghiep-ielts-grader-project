export type HighlightColor = "yellow" | "green" | "blue" | "pink" | "orange";

export interface HighlightColorMeta {
  id: HighlightColor;
  label: string;
  markClass: string;
  swatchClass: string;
  dotClass: string;
}

export const HIGHLIGHT_COLOR_LIST: HighlightColorMeta[] = [
  {
    id: "yellow",
    label: "Vàng",
    markClass: "bg-yellow-200 hover:bg-yellow-300/90 text-zinc-900",
    swatchClass: "bg-yellow-300 border-yellow-500",
    dotClass: "bg-yellow-400",
  },
  {
    id: "green",
    label: "Xanh lá",
    markClass: "bg-emerald-200 hover:bg-emerald-300/90 text-zinc-900",
    swatchClass: "bg-emerald-300 border-emerald-500",
    dotClass: "bg-emerald-500",
  },
  {
    id: "blue",
    label: "Xanh dương",
    markClass: "bg-sky-200 hover:bg-sky-300/90 text-zinc-900",
    swatchClass: "bg-sky-300 border-sky-500",
    dotClass: "bg-sky-500",
  },
  {
    id: "pink",
    label: "Hồng",
    markClass: "bg-rose-200 hover:bg-rose-300/90 text-zinc-900",
    swatchClass: "bg-rose-300 border-rose-500",
    dotClass: "bg-rose-500",
  },
  {
    id: "orange",
    label: "Cam",
    markClass: "bg-orange-200 hover:bg-orange-300/90 text-zinc-900",
    swatchClass: "bg-orange-300 border-orange-500",
    dotClass: "bg-orange-500",
  },
];

export const HIGHLIGHT_COLOR_MAP: Record<HighlightColor, HighlightColorMeta> = {
  yellow: HIGHLIGHT_COLOR_LIST[0],
  green: HIGHLIGHT_COLOR_LIST[1],
  blue: HIGHLIGHT_COLOR_LIST[2],
  pink: HIGHLIGHT_COLOR_LIST[3],
  orange: HIGHLIGHT_COLOR_LIST[4],
};

export interface ExamAnnotation {
  id: string;
  groupId?: string;
  scopeId: string;
  scopeLabel?: string;
  start: number;
  end: number;
  color: HighlightColor;
  quote: string;
  note?: string;
  createdAt: number;
}

export interface HighlightSegment {
  start: number;
  end: number;
  text: string;
  annotation: ExamAnnotation | null;
  isAiEvidence: boolean;
}

/**
 * Chuẩn hóa các vùng highlight chồng lấn theo sweep-line thành dải phẳng không lồng <mark>,
 * đồng thời hòa trộn gọn vùng soi chứng cứ AI (nếu có) vào đúng cùng văn bản gốc.
 */
export function buildHighlightSegments(
  text: string,
  annotations: ExamAnnotation[],
  evidenceQuote?: string | null
): HighlightSegment[] {
  const len = text.length;
  if (len === 0) return [];

  const valid = annotations
    .map((ann, idx) => ({
      ann,
      idx,
      start: Math.max(0, Math.min(len, ann.start)),
      end: Math.max(0, Math.min(len, ann.end)),
    }))
    .filter((item) => item.start < item.end);

  let aiStart = -1;
  let aiEnd = -1;
  const trimmedQuote = (evidenceQuote || "").trim();
  if (trimmedQuote.length > 0) {
    const idx = text.toLowerCase().indexOf(trimmedQuote.toLowerCase());
    if (idx !== -1) {
      aiStart = idx;
      aiEnd = idx + trimmedQuote.length;
    }
  }

  if (valid.length === 0 && aiStart === -1) {
    return [{ start: 0, end: len, text, annotation: null, isAiEvidence: false }];
  }

  const boundarySet = new Set<number>([0, len]);
  for (const item of valid) {
    boundarySet.add(item.start);
    boundarySet.add(item.end);
  }
  if (aiStart !== -1) {
    boundarySet.add(aiStart);
    boundarySet.add(aiEnd);
  }

  const bounds = Array.from(boundarySet).sort((a, b) => a - b);
  const rawSegments: HighlightSegment[] = [];

  for (let i = 0; i < bounds.length - 1; i++) {
    const segStart = bounds[i];
    const segEnd = bounds[i + 1];
    if (segStart >= segEnd) continue;

    let winner: { ann: ExamAnnotation; idx: number } | null = null;
    for (const item of valid) {
      if (item.start <= segStart && segEnd <= item.end) {
        if (
          !winner ||
          item.ann.createdAt > winner.ann.createdAt ||
          (item.ann.createdAt === winner.ann.createdAt && item.idx > winner.idx)
        ) {
          winner = { ann: item.ann, idx: item.idx };
        }
      }
    }

    const isAiEvidence = aiStart !== -1 && aiStart <= segStart && segEnd <= aiEnd;
    const prev = rawSegments[rawSegments.length - 1];
    const ann = winner ? winner.ann : null;

    if (prev && prev.annotation?.id === ann?.id && prev.isAiEvidence === isAiEvidence) {
      prev.end = segEnd;
      prev.text = text.slice(prev.start, segEnd);
    } else {
      rawSegments.push({
        start: segStart,
        end: segEnd,
        text: text.slice(segStart, segEnd),
        annotation: ann,
        isAiEvidence,
      });
    }
  }

  return rawSegments;
}

export type HtmlAstNode =
  | { kind: "text"; text: string; textIndex: number }
  | {
      kind: "el";
      tag: string;
      props: Record<string, string | number | Record<string, string>>;
      children: HtmlAstNode[];
    };

const SAFE_HTML_TAGS = new Set([
  "b", "strong", "i", "em", "u", "s", "br", "p", "span", "div", "sup", "sub", "small",
  "ul", "ol", "li", "h1", "h2", "h3", "h4", "h5", "h6",
  "table", "thead", "tbody", "tfoot", "tr", "td", "th", "caption", "colgroup", "col",
]);

const SAFE_STYLE_PROPS: Record<string, string> = {
  "text-align": "textAlign",
  width: "width",
  "min-width": "minWidth",
  "max-width": "maxWidth",
  "font-weight": "fontWeight",
  "font-style": "fontStyle",
  "text-decoration": "textDecoration",
  color: "color",
  "background-color": "backgroundColor",
  "vertical-align": "verticalAlign",
  "white-space": "whiteSpace",
};

function parseInlineStyle(styleRaw: string): Record<string, string> | undefined {
  const out: Record<string, string> = {};
  for (const decl of styleRaw.split(";")) {
    const colon = decl.indexOf(":");
    if (colon === -1) continue;
    const prop = decl.slice(0, colon).trim().toLowerCase();
    const val = decl.slice(colon + 1).trim();
    const camel = SAFE_STYLE_PROPS[prop];
    if (camel && val && !/url\s*\(|expression\s*\(|javascript:/i.test(val)) {
      out[camel] = val;
    }
  }
  return Object.keys(out).length > 0 ? out : undefined;
}

/**
 * Chuyển chuỗi HTML đã lọc bởi DOMPurify thành AST React an toàn để không dùng
 * dangerouslySetInnerHTML và giữ cho mọi text leaf có thể highlight độc lập.
 */
export function parseSanitizedHtmlToNodes(sanitizedHtml: string): HtmlAstNode[] {
  if (!sanitizedHtml) return [];
  if (typeof window === "undefined" || typeof DOMParser === "undefined") {
    const stripped = sanitizedHtml.replace(/<[^>]*>/g, "");
    return stripped ? [{ kind: "text", text: stripped, textIndex: 0 }] : [];
  }

  const doc = new DOMParser().parseFromString(`<div>${sanitizedHtml}</div>`, "text/html");
  const container = doc.body.firstElementChild;
  if (!container) return [];

  let nextTextIdx = 0;

  const walk = (node: Node): HtmlAstNode[] => {
    if (node.nodeType === 3) {
      const value = node.textContent || "";
      if (!value) return [];
      return [{ kind: "text", text: value, textIndex: nextTextIdx++ }];
    }
    if (node.nodeType !== 1) return [];

    const el = node as Element;
    const tag = el.tagName.toLowerCase();
    const childNodes: HtmlAstNode[] = [];
    el.childNodes.forEach((child) => {
      childNodes.push(...walk(child));
    });

    if (!SAFE_HTML_TAGS.has(tag)) {
      return childNodes;
    }

    const props: Record<string, string | number | Record<string, string>> = {};
    const className = el.getAttribute("class");
    if (className) props.className = className;
    const align = el.getAttribute("align");
    if (align) props.align = align;
    const colspan = el.getAttribute("colspan");
    if (colspan && /^\d+$/.test(colspan)) props.colSpan = Number(colspan);
    const rowspan = el.getAttribute("rowspan");
    if (rowspan && /^\d+$/.test(rowspan)) props.rowSpan = Number(rowspan);
    const styleRaw = el.getAttribute("style");
    if (styleRaw) {
      const parsedStyle = parseInlineStyle(styleRaw);
      if (parsedStyle) props.style = parsedStyle;
    }

    return [{ kind: "el", tag, props, children: childNodes }];
  };

  const result: HtmlAstNode[] = [];
  container.childNodes.forEach((child) => {
    result.push(...walk(child));
  });
  return result;
}
