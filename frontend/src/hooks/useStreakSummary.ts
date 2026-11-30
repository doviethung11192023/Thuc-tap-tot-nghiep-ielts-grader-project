"use client";

import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { getStreakSummary } from "@/services/learning-profile";

/**
 * Dùng chung React Query cache cho Header Streak Pill và Huy hiệu cạnh tên trên Topbar (0 request dư thừa).
 */
export function useStreakSummary() {
  const { user } = useAuth();
  return useQuery({
    queryKey: ["student-streak-summary", user?.id],
    queryFn: getStreakSummary,
    enabled: Boolean(user?.id),
    staleTime: 60_000,
    retry: 0,
  });
}
