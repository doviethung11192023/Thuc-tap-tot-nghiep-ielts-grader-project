"use client";

import React, { useEffect } from "react";
import dynamic from "next/dynamic";
import { usePathname } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { isGuideSuppressed, useSiteGuideStore } from "@/stores/site-guide-store";
import type { GuideRole } from "@/types/site-guide";

export const SITE_GUIDE_OPEN_EVENT = "moonlab:open-site-guide";

const GuideRuntimeLayer = dynamic(
  () => import("./GuideRuntimeLayer").then((m) => m.GuideRuntimeLayer),
  { ssr: false }
);

const EXAM_ROOM_URL_RE = /^\/test-practice\/(reading|listening|writing|speaking)\/[^/]+\/?$/;
const DETAIL_URL_RE = /^\/test-practice\/[^/]+\/[^/]+\/detail\/?$/;

function isExcludedPublicPath(pathname: string): boolean {
  if (pathname === "/") return true;
  return (
    pathname.startsWith("/login") ||
    pathname.startsWith("/register") ||
    pathname.startsWith("/forgot-password") ||
    pathname.startsWith("/reset-password") ||
    pathname.startsWith("/auth")
  );
}

function resolveGuideRole(userRole: string | undefined, pathname: string): GuideRole | null {
  const normalized: GuideRole =
    userRole === "admin" ? "admin" : userRole === "expert" ? "expert" : "student";

  if (pathname.startsWith("/admin")) return normalized === "admin" ? "admin" : null;
  if (pathname.startsWith("/expert")) {
    return normalized === "expert" || normalized === "admin" ? "expert" : null;
  }
  return "student";
}

export function SiteGuideHost() {
  const pathname = usePathname() || "/";
  const { user } = useAuth();
  const suppressReasons = useSiteGuideStore((s) => s.suppressReasons);
  const hydrateForUser = useSiteGuideStore((s) => s.hydrateForUser);
  const clearOnSignOut = useSiteGuideStore((s) => s.clearOnSignOut);
  const setOpen = useSiteGuideStore((s) => s.setOpen);

  const isAuthExcluded = isExcludedPublicPath(pathname);
  const isExamUrl = EXAM_ROOM_URL_RE.test(pathname);
  const suppressed = isGuideSuppressed(suppressReasons) || isExamUrl;
  const activeRole = user?.is_active ? resolveGuideRole(user.role, pathname) : null;

  useEffect(() => {
    if (!user?.id) {
      clearOnSignOut();
      return;
    }
    hydrateForUser(user.id);
  }, [user?.id, hydrateForUser, clearOnSignOut]);

  useEffect(() => {
    if (suppressed || isAuthExcluded || !activeRole) return;
    const onOpenEvent = () => setOpen(true);
    window.addEventListener(SITE_GUIDE_OPEN_EVENT, onOpenEvent);
    return () => window.removeEventListener(SITE_GUIDE_OPEN_EVENT, onOpenEvent);
  }, [suppressed, isAuthExcluded, activeRole, setOpen]);

  if (isAuthExcluded || suppressed || !activeRole) {
    return null;
  }

  const isHeaderOnlyRoute =
    DETAIL_URL_RE.test(pathname) ||
    pathname.startsWith("/results/") ||
    pathname.startsWith("/admin") ||
    pathname.startsWith("/expert");

  return (
    <GuideRuntimeLayer
      role={activeRole}
      pathname={pathname}
      showFloatingLauncher={!isHeaderOnlyRoute}
    />
  );
}
