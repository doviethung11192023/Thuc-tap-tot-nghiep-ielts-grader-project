"use client";

import React, { useState } from "react";
import { CalendarDays, ChevronDown, ChevronUp, Plus, RotateCcw, Trash2 } from "lucide-react";
import type { SpeakingAiContext, SpeakingDetailJson } from "@/types";

interface Props {
  aiOverall?: SpeakingAiContext["overall"];
  detailJson: SpeakingDetailJson;
  onChangeDetailJson: (updated: SpeakingDetailJson) => void;
}

export function ExpertSpeakingOverallPlanEditor({
  aiOverall,
  detailJson,
  onChangeDetailJson,
}: Props) {
  const [open, setOpen] = useState(false);

  const actions = detailJson.overall?.priority_actions ?? aiOverall?.priority_actions ?? [];
  const plan = detailJson.overall?.seven_day_plan ?? aiOverall?.seven_day_plan ?? [];

  const updateOverall = (patch: NonNullable<SpeakingDetailJson["overall"]>) => {
    onChangeDetailJson({
      ...detailJson,
      overall: {
        ...(detailJson.overall || {}),
        ...patch,
      },
    });
  };

  const handleReset = () => {
    const next = { ...detailJson };
    delete next.overall;
    onChangeDetailJson(next);
  };

  return (
    <div className="mt-4 bg-white rounded-2xl border border-zinc-200 shadow-xs overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((p) => !p)}
        aria-expanded={open}
        className="w-full px-4 py-3 flex items-center justify-between gap-2 bg-zinc-50/80 hover:bg-zinc-100/70 transition-colors cursor-pointer"
      >
        <span className="text-xs font-bold text-zinc-900 flex items-center gap-1.5">
          <CalendarDays className="w-4 h-4 text-[#932120]" />
          Lộ trình ưu tiên &amp; Kế hoạch 7 ngày ({actions.length} ưu tiên · {plan.length} ngày)
        </span>
        {open ? <ChevronUp className="w-4 h-4 text-zinc-500" /> : <ChevronDown className="w-4 h-4 text-zinc-500" />}
      </button>

      {open && (
        <div className="p-4 space-y-4 text-xs border-t border-zinc-200">
          {detailJson.overall && aiOverall && (
            <div className="flex justify-end">
              <button
                type="button"
                onClick={handleReset}
                className="text-[11px] font-semibold text-zinc-600 hover:text-[#932120] inline-flex items-center gap-1 cursor-pointer"
              >
                <RotateCcw className="w-3 h-3" /> Khôi phục gợi ý AI
              </button>
            </div>
          )}

          {/* Priority Actions */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-zinc-800">Ưu tiên cải thiện ({actions.length})</span>
              <button
                type="button"
                onClick={() =>
                  updateOverall({
                    priority_actions: [...actions, { focus: "", why: "", practice_activity: "" }],
                  })
                }
                className="text-[11px] font-bold text-[#932120] hover:underline inline-flex items-center gap-0.5 cursor-pointer"
              >
                <Plus className="w-3 h-3" /> Thêm ưu tiên
              </button>
            </div>
            {actions.map((act, idx) => (
              <div key={idx} className="p-2.5 rounded-xl bg-zinc-50 border border-zinc-200 space-y-1.5">
                <div className="flex items-center gap-1.5">
                  <input
                    type="text"
                    value={act.focus}
                    onChange={(e) =>
                      updateOverall({
                        priority_actions: actions.map((x, i) => (i === idx ? { ...x, focus: e.target.value } : x)),
                      })
                    }
                    placeholder="Trọng tâm cải thiện..."
                    className="flex-1 p-1.5 bg-white border border-zinc-300 rounded font-semibold"
                  />
                  <button
                    type="button"
                    onClick={() =>
                      updateOverall({ priority_actions: actions.filter((_, i) => i !== idx) })
                    }
                    className="text-zinc-400 hover:text-red-600 p-1 cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
                <input
                  type="text"
                  value={act.why}
                  onChange={(e) =>
                    updateOverall({
                      priority_actions: actions.map((x, i) => (i === idx ? { ...x, why: e.target.value } : x)),
                    })
                  }
                  placeholder="Vì sao quan trọng..."
                  className="w-full p-1.5 bg-white border border-zinc-300 rounded"
                />
                <input
                  type="text"
                  value={act.practice_activity}
                  onChange={(e) =>
                    updateOverall({
                      priority_actions: actions.map((x, i) =>
                        i === idx ? { ...x, practice_activity: e.target.value } : x
                      ),
                    })
                  }
                  placeholder="Bài tập thực hành khuyến nghị..."
                  className="w-full p-1.5 bg-white border border-zinc-300 rounded text-blue-800"
                />
              </div>
            ))}
          </div>

          {/* 7-Day Plan */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-zinc-800">Kế hoạch 7 ngày ({plan.length})</span>
              <button
                type="button"
                onClick={() =>
                  updateOverall({
                    seven_day_plan: [...plan, { day: plan.length + 1, task: "" }],
                  })
                }
                className="text-[11px] font-bold text-[#932120] hover:underline inline-flex items-center gap-0.5 cursor-pointer"
              >
                <Plus className="w-3 h-3" /> Thêm ngày
              </button>
            </div>
            <div className="space-y-1.5">
              {plan.map((item, idx) => (
                <div key={idx} className="flex items-start gap-2">
                  <span className="px-2 py-1.5 rounded bg-zinc-100 border border-zinc-200 font-bold text-[11px] shrink-0">
                    Ngày {item.day}
                  </span>
                  <input
                    type="text"
                    value={item.task}
                    onChange={(e) =>
                      updateOverall({
                        seven_day_plan: plan.map((x, i) => (i === idx ? { ...x, task: e.target.value } : x)),
                      })
                    }
                    placeholder={`Nhiệm vụ ngày ${item.day}...`}
                    className="flex-1 p-1.5 bg-white border border-zinc-300 rounded"
                  />
                  <button
                    type="button"
                    onClick={() =>
                      updateOverall({ seven_day_plan: plan.filter((_, i) => i !== idx) })
                    }
                    className="text-zinc-400 hover:text-red-600 p-1.5 cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
