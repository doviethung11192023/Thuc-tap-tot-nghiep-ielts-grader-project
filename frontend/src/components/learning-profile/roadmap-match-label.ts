import type { LearningProfileOverviewData } from "@/types/learning-profile";

export type RoadmapMatchBasis = "none" | "few" | "enough";

/**
 * Điểm phù hợp dựa trên bao nhiêu dữ liệu của kỹ năng ưu tiên:
 * none = chưa có band (điểm chỉ là giá trị mặc định); few = chỉ có Practice hoặc mới 1 bài Mock; enough = từ 2 bài Mock.
 */
export function getRoadmapMatchBasis(
  overview: Pick<LearningProfileOverviewData, "roadmap" | "current_bands"> | null | undefined
): RoadmapMatchBasis {
  const roadmap = overview?.roadmap;
  if (!roadmap || roadmap.is_diagnostic) return "none";
  const band = overview?.current_bands?.[roadmap.priority_skill as "listening" | "reading" | "writing" | "speaking"];
  return band?.low_confidence ? "few" : "enough";
}

export function roadmapMatchLabel(score: number, basis: RoadmapMatchBasis): string {
  return basis === "none" ? "Bài khởi động" : `Phù hợp ${score}%`;
}

export const FEW_ATTEMPTS_NOTE = "ước lượng từ ít bài";
