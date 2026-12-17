export interface CutoutRect {
  top: number;
  left: number;
  width: number;
  height: number;
}

/**
 * Toạ độ khung sáng theo viewport, KHÔNG kẹp về 0: phần tử cuộn lên khỏi màn hình thì top âm.
 * Kẹp về 0 (bản cũ) giữ nguyên chiều cao nên khung trượt theo màn hình thay vì bám phần tử.
 */
export function measureElementRect(el: Element, pad = 8): CutoutRect {
  const r = el.getBoundingClientRect();
  return {
    top: r.top - pad,
    left: r.left - pad,
    width: Math.max(24, r.width + pad * 2),
    height: Math.max(24, r.height + pad * 2),
  };
}

/**
 * Mép dưới của header dính (sticky/fixed) trên cùng trang. Nội dung cuộn chui dưới header,
 * nên khung sáng phải bắt đầu từ đây; không thì khung "soi" luôn cả header đỏ.
 */
export function measureTopInset(): number {
  for (const h of Array.from(document.querySelectorAll("header"))) {
    const pos = window.getComputedStyle(h).position;
    if (pos !== "sticky" && pos !== "fixed") continue;
    const r = h.getBoundingClientRect();
    if (r.top <= 1 && r.bottom > 0) return r.bottom;
  }
  return 0;
}

/** Phần khung nằm trong vùng nội dung thấy được (dưới header, trên đáy viewport); null nếu khuất hẳn. */
export function clipToVisible(rect: CutoutRect, topInset: number, viewportH: number): CutoutRect | null {
  const top = Math.max(topInset, rect.top);
  const bottom = Math.min(viewportH, rect.top + rect.height);
  if (bottom - top < 8) return null;
  return { ...rect, top, height: bottom - top };
}

/** Đặt popover dưới khung, không đủ chỗ thì trên khung, cuối cùng đè lên mép trên khung; không chui dưới header. */
export function computePopoverCoords(
  visible: CutoutRect,
  viewportW: number,
  viewportH: number,
  topInset = 0,
  popoverW = 340,
  popoverH = 220
): { top: number; left: number; width: number } {
  const safeW = Math.min(popoverW, Math.max(260, viewportW - 24));
  const spaceBelow = viewportH - (visible.top + visible.height);
  const spaceAbove = visible.top - topInset;

  let top: number;
  if (spaceBelow >= popoverH + 16) {
    top = visible.top + visible.height + 12;
  } else if (spaceAbove >= popoverH + 16) {
    top = visible.top - popoverH - 12;
  } else {
    top = Math.max(topInset + 12, Math.min(viewportH - popoverH - 12, visible.top + 12));
  }

  const centeredLeft = visible.left + visible.width / 2 - safeW / 2;
  const left = Math.max(12, Math.min(viewportW - safeW - 12, centeredLeft));

  return { top, left, width: safeW };
}
