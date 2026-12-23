"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { LazyMotion } from "motion/react";
import { Toaster } from "sonner";
import { SiteGuideHost } from "@/components/guide/SiteGuideHost";
import { onAccountChange } from "@/lib/account-scoped-cache";
import { isChunkLoadError, tryAutoRecoverChunkError } from "@/lib/chunk-error-recovery";

const GlobalCommandPalette = dynamic(
  () => import("@/components/ui/command-palette").then((mod) => mod.GlobalCommandPalette),
  { ssr: false }
);

const loadMotionFeatures = () => import("motion/react").then((mod) => mod.domMax);

export default function Providers({ children }: { children: React.ReactNode }) {
  useEffect(() => {
    const onWindowError = (event: ErrorEvent) => {
      if (isChunkLoadError(event.error || event.message)) {
        tryAutoRecoverChunkError();
      }
    };
    const onUnhandledRejection = (event: PromiseRejectionEvent) => {
      if (isChunkLoadError(event.reason)) {
        event.preventDefault();
        tryAutoRecoverChunkError();
      }
    };
    window.addEventListener("error", onWindowError);
    window.addEventListener("unhandledrejection", onUnhandledRejection);
    return () => {
      window.removeEventListener("error", onWindowError);
      window.removeEventListener("unhandledrejection", onUnhandledRejection);
    };
  }, []);
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 2 * 60 * 1000, // 2 phút: bấm Back quay lại trang cũ hiển thị tức thì
            gcTime: 10 * 60 * 1000, // Giữ cache 10 phút trong bộ nhớ
            refetchOnWindowFocus: false,
            retry: 1,
          },
        },
      })
  );

  // Thông báo, hồ sơ Expert... dùng khoá không kèm tài khoản: bỏ khi người khác đăng nhập trong cùng tab
  useEffect(
    () =>
      onAccountChange((userId) => {
        queryClient.removeQueries({ type: "inactive" });
        // Lúc đăng xuất không còn phiên để gọi API nên chỉ tải lại khi đã có người mới
        if (userId) void queryClient.resetQueries({ type: "active" });
      }),
    [queryClient]
  );

  return (
    <QueryClientProvider client={queryClient}>
      <LazyMotion features={loadMotionFeatures} strict>
        {children}
        <GlobalCommandPalette />
        <SiteGuideHost />
        <Toaster
          position="top-right"
          richColors
          closeButton
          toastOptions={{
            className: "font-sans",
          }}
        />
      </LazyMotion>
    </QueryClientProvider>
  );
}
