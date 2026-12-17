"use client";

import { useEffect } from "react";

// Phím cuộn trang bị chặn khi đang soi (Space chỉ chặn khi không đứng trên nút/ô nhập)
const SCROLL_KEYS = new Set(["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", " "]);

/**
 * Khoá cuộn trang khi spotlight đang mở: khung sáng đứng yên trên phần tử như một modal, popover không
 * bị bỏ lại khi phần tử trôi khỏi màn hình. Chặn ở mức sự kiện (wheel/touch/phím) nên đúng với mọi vùng
 * cuộn, window hay div. scrollIntoView lúc mở là cuộn bằng code nên không bị chặn.
 * Bảng MoonGuide (data-guide-ui) vẫn cuộn/bấm phím bình thường.
 */
export function useGuideSpotlightScrollLock(active: boolean) {
  useEffect(() => {
    if (!active) return;
    // Popover spotlight không có gì để cuộn: lăn chuột trên nó vẫn phải bị chặn, kẻo trang cuộn theo
    const insideGuideUi = (t: EventTarget | null) =>
      t instanceof Element && !t.closest("[data-guide-spotlight]") && Boolean(t.closest("[data-guide-ui='true']"));
    const blockPointerScroll = (e: Event) => {
      if (!insideGuideUi(e.target)) e.preventDefault();
    };
    const blockKeyScroll = (e: KeyboardEvent) => {
      if (!SCROLL_KEYS.has(e.key) || insideGuideUi(e.target)) return;
      const el = e.target as HTMLElement | null;
      if (e.key === " " && el && /^(BUTTON|INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) return;
      e.preventDefault();
    };
    const opts = { capture: true, passive: false } as const;
    window.addEventListener("wheel", blockPointerScroll, opts);
    window.addEventListener("touchmove", blockPointerScroll, opts);
    window.addEventListener("keydown", blockKeyScroll, { capture: true });
    return () => {
      window.removeEventListener("wheel", blockPointerScroll, opts);
      window.removeEventListener("touchmove", blockPointerScroll, opts);
      window.removeEventListener("keydown", blockKeyScroll, { capture: true });
    };
  }, [active]);
}
