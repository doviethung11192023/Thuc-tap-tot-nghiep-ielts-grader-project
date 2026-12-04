"use client";

export interface ExtractedScopeRange {
  scopeId: string;
  scopeLabel?: string;
  start: number;
  end: number;
  quote: string;
}

export interface SelectionExtraction {
  ranges: ExtractedScopeRange[];
  anchorRect: { left: number; top: number; right: number; bottom: number };
}

const BLOCKED_ANCESTOR_SELECTOR =
  "input, textarea, select, button, [data-no-highlight='true'], [data-hl-toolbar='true'], [data-hl-drawer='true']";

export function hasActiveTextSelection(): boolean {
  if (typeof window === "undefined") return false;
  const sel = window.getSelection();
  return Boolean(sel && !sel.isCollapsed && sel.toString().trim().length > 0);
}

function isInsideBlockedElement(node: Node | null): boolean {
  if (!node) return false;
  const el = node.nodeType === 1 ? (node as Element) : node.parentElement;
  return Boolean(el?.closest(BLOCKED_ANCESTOR_SELECTOR));
}

function collectScopeTextNodes(scopeEl: Element): Text[] {
  const nodes: Text[] = [];
  const walker = document.createTreeWalker(scopeEl, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      const parent = node.parentElement;
      if (parent?.closest("[data-hl-ignore='true']")) {
        return NodeFilter.FILTER_REJECT;
      }
      return node.nodeValue && node.nodeValue.length > 0
        ? NodeFilter.FILTER_ACCEPT
        : NodeFilter.FILTER_SKIP;
    },
  });
  let curr = walker.nextNode();
  while (curr) {
    nodes.push(curr as Text);
    curr = walker.nextNode();
  }
  return nodes;
}

export function extractSelectionRanges(rootEl: HTMLElement): SelectionExtraction | null {
  if (typeof window === "undefined") return null;
  const sel = window.getSelection();
  if (!sel || sel.rangeCount === 0 || sel.isCollapsed) return null;

  const range = sel.getRangeAt(0);
  if (!range.toString().trim()) return null;
  if (!rootEl.contains(range.startContainer) || !rootEl.contains(range.endContainer)) {
    return null;
  }
  if (isInsideBlockedElement(range.startContainer) || isInsideBlockedElement(range.endContainer)) {
    return null;
  }

  const scopeEls = Array.from(rootEl.querySelectorAll<HTMLElement>("[data-hl-scope]"));
  const ranges: ExtractedScopeRange[] = [];

  for (const scopeEl of scopeEls) {
    if (!range.intersectsNode(scopeEl)) continue;
    const scopeId = scopeEl.getAttribute("data-hl-scope");
    if (!scopeId) continue;
    const scopeLabel = scopeEl.getAttribute("data-hl-label") || undefined;

    const textNodes = collectScopeTextNodes(scopeEl);
    if (textNodes.length === 0) continue;

    let fullText = "";
    let startOffset = -1;
    let endOffset = -1;

    for (const tn of textNodes) {
      const nodeLen = tn.nodeValue?.length || 0;
      const baseOffset = fullText.length;
      fullText += tn.nodeValue || "";

      if (!range.intersectsNode(tn)) continue;

      const localStart = tn === range.startContainer ? range.startOffset : 0;
      const localEnd = tn === range.endContainer ? range.endOffset : nodeLen;
      if (localStart >= localEnd) continue;

      const absStart = baseOffset + localStart;
      const absEnd = baseOffset + localEnd;
      if (startOffset === -1) startOffset = absStart;
      endOffset = absEnd;
    }

    if (startOffset === -1 || endOffset <= startOffset) continue;

    let sliced = fullText.slice(startOffset, endOffset);
    const leadingWs = sliced.length - sliced.trimStart().length;
    const trailingWs = sliced.length - sliced.trimEnd().length;
    const cleanStart = startOffset + leadingWs;
    const cleanEnd = endOffset - trailingWs;
    sliced = fullText.slice(cleanStart, cleanEnd);

    if (cleanStart < cleanEnd && sliced.length > 0) {
      ranges.push({
        scopeId,
        scopeLabel,
        start: cleanStart,
        end: cleanEnd,
        quote: sliced,
      });
    }
  }

  if (ranges.length === 0) return null;

  const rect = range.getBoundingClientRect();
  return {
    ranges,
    anchorRect: {
      left: rect.left,
      top: rect.top,
      right: rect.right,
      bottom: rect.bottom,
    },
  };
}
