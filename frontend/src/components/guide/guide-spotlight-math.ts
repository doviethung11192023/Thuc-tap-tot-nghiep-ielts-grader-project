export interface CutoutRect {
  top: number;
  left: number;
  width: number;
  height: number;
}

export function measureElementRect(el: Element, pad = 8): CutoutRect {
  const r = el.getBoundingClientRect();
  const top = Math.max(0, r.top - pad);
  const left = Math.max(0, r.left - pad);
  return {
    top,
    left,
    width: Math.max(24, r.width + pad * 2),
    height: Math.max(24, r.height + pad * 2),
  };
}

export function computePopoverCoords(
  rect: CutoutRect,
  viewportW: number,
  viewportH: number,
  popoverW = 340,
  popoverH = 220
): { top: number; left: number; width: number } {
  const safeW = Math.min(popoverW, Math.max(260, viewportW - 24));
  const spaceBelow = viewportH - (rect.top + rect.height);
  const spaceAbove = rect.top;

  let top: number;
  if (spaceBelow >= popoverH + 16) {
    top = rect.top + rect.height + 12;
  } else if (spaceAbove >= popoverH + 16) {
    top = rect.top - popoverH - 12;
  } else {
    top = Math.max(12, Math.min(viewportH - popoverH - 12, rect.top + 12));
  }

  const centeredLeft = rect.left + rect.width / 2 - safeW / 2;
  const left = Math.max(12, Math.min(viewportW - safeW - 12, centeredLeft));

  return { top, left, width: safeW };
}
