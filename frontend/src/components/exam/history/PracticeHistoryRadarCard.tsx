"use client";

import React from "react";
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer, Tooltip as RechartsTooltip } from "recharts";
import type { SkillScore } from "@/types/learning-profile";
import { RadarScoreTooltip } from "@/components/learning-profile/RadarScoreTooltip";

interface PracticeHistoryRadarCardProps {
  radarData: SkillScore[];
  overallScore: number;
}

export function PracticeHistoryRadarCard({ radarData, overallScore }: PracticeHistoryRadarCardProps) {
  const scoreMap: Record<string, { score: number; count?: number }> = {};
  for (const item of radarData) {
    scoreMap[item.skill.toLowerCase()] = { score: item.score, count: item.count };
  }

  const chartData = [
    { skill: "Overall", score: overallScore, count: scoreMap["overview"]?.count },
    { skill: "Listening", score: scoreMap["listening"]?.score ?? 0, count: scoreMap["listening"]?.count },
    { skill: "Reading", score: scoreMap["reading"]?.score ?? 0, count: scoreMap["reading"]?.count },
    { skill: "Speaking", score: scoreMap["speaking"]?.score ?? 0, count: scoreMap["speaking"]?.count },
    { skill: "Writing", score: scoreMap["writing"]?.score ?? 0, count: scoreMap["writing"]?.count },
  ];

  return (
    <div className="bg-white rounded-3xl border border-zinc-200/90 p-5 shadow-2xs space-y-4">
      <div>
        <h3 className="font-black text-zinc-900 text-sm tracking-tight">Điểm trung bình theo kỹ năng</h3>
        <p className="text-xs text-zinc-500 mt-0.5">Tổng hợp từ các bài Test Practice đã hoàn thành</p>
      </div>

      <div className="relative w-full flex flex-col items-center">
        <div className="text-center mb-1">
          <div className="text-2xl font-black text-[#2563eb]">{overallScore.toFixed(1)}</div>
          <div className="text-[11px] font-bold text-zinc-500 uppercase tracking-wider">Overall</div>
        </div>

        <div className="h-56 w-full max-w-[280px]">
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart cx="50%" cy="50%" outerRadius="75%" data={chartData}>
              <PolarGrid stroke="#e4e4e7" strokeDasharray="3 3" />
              <PolarAngleAxis
                dataKey="skill"
                tick={(props: any) => {
                  const { x, y, payload } = props;
                  const skillName = payload.value;
                  const found = chartData.find((d) => d.skill === skillName);
                  const val = found?.score ?? 0;
                  if (skillName === "Overall") return <g />;

                  return (
                    <g transform={`translate(${x},${y})`}>
                      <text
                        x={0}
                        y={-6}
                        textAnchor="middle"
                        fill="#2563eb"
                        className="text-xs font-black"
                        fontSize={12}
                        fontWeight={800}
                      >
                        {val.toFixed(1)}
                      </text>
                      <text
                        x={0}
                        y={8}
                        textAnchor="middle"
                        fill="#71717a"
                        className="text-[10px] font-bold"
                        fontSize={10}
                        fontWeight={600}
                      >
                        {skillName}
                      </text>
                    </g>
                  );
                }}
              />
              <PolarRadiusAxis domain={[0, 9]} tick={false} axisLine={false} />
              <Radar
                name="Band"
                dataKey="score"
                stroke="#2563eb"
                strokeWidth={2.5}
                fill="#3b82f6"
                fillOpacity={0.18}
              />
              <RechartsTooltip content={<RadarScoreTooltip />} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
