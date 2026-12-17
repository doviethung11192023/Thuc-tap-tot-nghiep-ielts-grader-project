import { Loader2 } from "lucide-react";

/** Hiện ngay khi bấm "Xem lời giải", trong lúc trình duyệt tải trang chi tiết. */
export default function DetailLoading() {
  return (
    <div role="status" className="flex min-h-[60vh] flex-col items-center justify-center gap-3 text-sm font-semibold text-zinc-600">
      <Loader2 className="h-8 w-8 animate-spin text-[#932120]" />
      Đang mở lời giải...
    </div>
  );
}
