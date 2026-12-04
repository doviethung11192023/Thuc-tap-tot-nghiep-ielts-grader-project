"use client";

import React from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

const DEFAULT_PAGE_SIZES = [10, 20, 50] as const;

interface AdminTablePaginationProps {
  page: number;
  pageSize: number;
  total: number;
  unit?: string;
  pageSizes?: readonly number[];
  onPageChange: (page: number) => void;
  onPageSizeChange?: (size: number) => void;
}

function visiblePageNumbers(current: number, totalPages: number): (number | "dots")[] {
  if (totalPages <= 7) return Array.from({ length: totalPages }, (_, i) => i + 1);
  const pages: (number | "dots")[] = [1];
  const left = Math.max(2, current - 1);
  const right = Math.min(totalPages - 1, current + 1);
  if (left > 2) pages.push("dots");
  for (let p = left; p <= right; p += 1) pages.push(p);
  if (right < totalPages - 1) pages.push("dots");
  pages.push(totalPages);
  return pages;
}

export function AdminTablePagination({
  page,
  pageSize,
  total,
  unit = "mục",
  pageSizes = DEFAULT_PAGE_SIZES,
  onPageChange,
  onPageSizeChange,
}: AdminTablePaginationProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const safePage = Math.min(Math.max(1, page), totalPages);
  const startIdx = (safePage - 1) * pageSize;
  const from = total === 0 ? 0 : startIdx + 1;
  const to = Math.min(startIdx + pageSize, total);
  const pageNumbers = visiblePageNumbers(safePage, totalPages);

  return (
    <div className="px-4 py-3 border-t border-zinc-200 bg-zinc-50/50 flex flex-wrap items-center justify-between gap-2 text-xs text-zinc-600">
      <div className="flex items-center gap-2.5">
        <span className="font-semibold tabular-nums">
          Hiển thị {from}–{to} / {total} {unit}
        </span>
        {onPageSizeChange && (
          <select
            aria-label="Số dòng mỗi trang"
            value={pageSize}
            onChange={(e) => onPageSizeChange(Number(e.target.value))}
            className="px-2 py-1 rounded-lg border border-zinc-200 bg-white text-xs font-bold text-zinc-700 cursor-pointer"
          >
            {pageSizes.map((size) => (
              <option key={size} value={size}>
                {size} / trang
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="flex items-center gap-1">
        <button
          type="button"
          aria-label="Trang trước"
          disabled={safePage <= 1}
          onClick={() => onPageChange(Math.max(1, safePage - 1))}
          className="p-1.5 rounded-lg border border-zinc-200 bg-white hover:bg-zinc-50 disabled:opacity-40 disabled:pointer-events-none cursor-pointer"
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
        {pageNumbers.map((item, idx) =>
          item === "dots" ? (
            <span key={`dots-${idx}`} className="px-1.5 text-zinc-400 font-bold">
              …
            </span>
          ) : (
            <button
              key={item}
              type="button"
              aria-current={item === safePage ? "page" : undefined}
              onClick={() => onPageChange(item)}
              className={`min-w-7 h-7 px-2 rounded-lg text-xs font-bold tabular-nums cursor-pointer ${
                item === safePage
                  ? "bg-[#932120] text-white"
                  : "border border-zinc-200 bg-white text-zinc-700 hover:bg-zinc-50"
              }`}
            >
              {item}
            </button>
          )
        )}
        <button
          type="button"
          aria-label="Trang sau"
          disabled={safePage >= totalPages}
          onClick={() => onPageChange(Math.min(totalPages, safePage + 1))}
          className="p-1.5 rounded-lg border border-zinc-200 bg-white hover:bg-zinc-50 disabled:opacity-40 disabled:pointer-events-none cursor-pointer"
        >
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
