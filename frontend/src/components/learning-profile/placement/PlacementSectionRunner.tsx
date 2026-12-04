"use client";

import React, { useEffect, useMemo, useState } from "react";
import { BookOpen, Clock, Headphones, Loader2, Send, ArrowRight, ArrowLeft } from "lucide-react";
import { sanitizeHtml } from "@/lib/sanitize-html";
import { useSuppressSiteGuide } from "@/stores/site-guide-store";
import type { PlacementQuestion, PlacementQuestionGroup, PlacementSectionPayload, PlacementSessionStart } from "@/types/learning-profile";

interface PlacementSectionRunnerProps {
  session: PlacementSessionStart;
  submitting: boolean;
  onSubmit: (
    listeningAnswers: Record<string, string | string[]>,
    readingAnswers: Record<string, string | string[]>,
    timeSpentSec: number
  ) => Promise<void>;
}

function countFilled(sec: PlacementSectionPayload, answers: Record<string, string | string[]>): number {
  let cnt = 0;
  for (const g of sec.question_groups || []) {
    for (const q of g.questions || []) {
      const val = answers[q.id];
      if (Array.isArray(val) ? val.some((v) => v.trim()) : Boolean(val && String(val).trim())) {
        cnt += 1;
      }
    }
  }
  return cnt;
}

function totalQuestions(sec: PlacementSectionPayload): number {
  return (sec.question_groups || []).reduce((acc, g) => acc + (g.questions?.length || 0), 0);
}

function QuestionGroupCard({
  group,
  answers,
  onSet,
}: {
  group: PlacementQuestionGroup;
  answers: Record<string, string | string[]>;
  onSet: (qid: string, val: string) => void;
}) {
  const subtype = (group.content?.ui_question_type || "").toLowerCase();
  const isTfng = group.question_type === "true_false_not_given" || subtype.includes("true_false");
  const isYnng = subtype.includes("yes_no");
  const pool = group.content?.options_pool || [];
  const selectCount = group.content?.select_count || 0;
  const isMulti = selectCount > 1 && group.questions.length === selectCount && pool.length > 0;

  const selectedMulti = useMemo(() => {
    if (!isMulti) return [];
    return group.questions.map((q) => String(answers[q.id] || "").trim()).filter(Boolean);
  }, [group.questions, answers, isMulti]);

  const toggleMulti = (key: string) => {
    const next = selectedMulti.includes(key)
      ? selectedMulti.filter((k) => k !== key)
      : selectedMulti.length < selectCount
      ? [...selectedMulti, key]
      : selectedMulti;
    group.questions.forEach((q, idx) => onSet(q.id, next[idx] || ""));
  };

  return (
    <div className="rounded-2xl border border-zinc-200 bg-zinc-50/70 p-4 space-y-3 text-xs">
      {group.instructions && (
        <div className="font-semibold text-zinc-800 whitespace-pre-line leading-relaxed" dangerouslySetInnerHTML={{ __html: sanitizeHtml(group.instructions) }} />
      )}
      {group.image_key && (
        <img src={group.image_key} alt="Question diagram" className="max-h-60 rounded-xl border border-zinc-200 bg-white object-contain" />
      )}
      {group.content?.template && (
        <div className="p-3 rounded-xl bg-white border border-zinc-200 text-zinc-700 whitespace-pre-line leading-relaxed" dangerouslySetInnerHTML={{ __html: sanitizeHtml(group.content.template) }} />
      )}
      {isMulti ? (
        <div className="space-y-2">
          <div className="text-[11px] font-bold text-[#932120]">Chọn đúng {selectCount} đáp án (Câu {group.questions[0]?.number}–{group.questions[group.questions.length - 1]?.number}):</div>
          <div className="grid grid-cols-1 gap-1.5">
            {pool.map((opt) => {
              const key = String(opt.key || "");
              const active = selectedMulti.includes(key);
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => toggleMulti(key)}
                  className={`text-left px-3 py-2 rounded-xl border font-medium transition-colors cursor-pointer ${
                    active ? "bg-[#932120] text-white border-[#932120]" : "bg-white text-zinc-800 border-zinc-200 hover:border-zinc-400"
                  }`}
                >
                  <strong className="mr-1.5">{key}.</strong>{opt.text}
                </button>
              );
            })}
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          {group.questions.map((q: PlacementQuestion) => {
            const cur = String(answers[q.id] || "");
            const qOpts = (q.options || []).filter((o) => Boolean(o.key));
            const tfChoices = isYnng ? ["YES", "NO", "NOT GIVEN"] : ["TRUE", "FALSE", "NOT GIVEN"];
            return (
              <div key={q.id} className="bg-white rounded-xl border border-zinc-200 p-3 space-y-2">
                <div className="font-bold text-zinc-900">
                  <span className="inline-block min-w-[26px] text-[#932120]">Câu {q.number}.</span>{" "}
                  <span>{q.prompt || "Điền đáp án phù hợp"}</span>
                </div>
                {isTfng || isYnng ? (
                  <div className="flex flex-wrap gap-1.5">
                    {tfChoices.map((choice) => (
                      <button
                        key={choice}
                        type="button"
                        onClick={() => onSet(q.id, choice)}
                        className={`px-3 py-1.5 rounded-lg border text-[11px] font-bold cursor-pointer ${
                          cur === choice ? "bg-[#932120] text-white border-[#932120]" : "bg-zinc-50 text-zinc-700 border-zinc-200 hover:bg-zinc-100"
                        }`}
                      >
                        {choice}
                      </button>
                    ))}
                  </div>
                ) : qOpts.length > 0 ? (
                  <div className="space-y-1">
                    {qOpts.map((opt) => (
                      <button
                        key={opt.key}
                        type="button"
                        onClick={() => onSet(q.id, String(opt.key || ""))}
                        className={`w-full text-left px-3 py-1.5 rounded-lg border transition-colors cursor-pointer ${
                          cur === opt.key ? "bg-[#932120] text-white border-[#932120] font-semibold" : "bg-zinc-50 text-zinc-800 border-zinc-200 hover:bg-zinc-100"
                        }`}
                      >
                        <strong className="mr-1.5">{opt.key}.</strong>{opt.text}
                      </button>
                    ))}
                  </div>
                ) : pool.length > 0 ? (
                  <select
                    value={cur}
                    onChange={(e) => onSet(q.id, e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-zinc-300 bg-white font-semibold text-zinc-800 focus:outline-none focus:ring-1 focus:ring-[#932120]"
                  >
                    <option value="">-- Chọn đáp án --</option>
                    {pool.map((opt) => (
                      <option key={opt.key} value={opt.key}>{opt.key}. {opt.text}</option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={cur}
                    onChange={(e) => onSet(q.id, e.target.value)}
                    placeholder={q.max_words ? `Tối đa ${q.max_words} từ...` : "Nhập câu trả lời..."}
                    className="w-full px-3 py-2 rounded-lg border border-zinc-300 bg-white text-zinc-900 focus:outline-none focus:ring-1 focus:ring-[#932120]"
                  />
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export function PlacementSectionRunner({ session, submitting, onSubmit }: PlacementSectionRunnerProps) {
  useSuppressSiteGuide("placement-runner");
  const [step, setStep] = useState<"listening" | "reading">("listening");
  const [lAns, setLAns] = useState<Record<string, string | string[]>>({});
  const [rAns, setRAns] = useState<Record<string, string | string[]>>({});
  const totalSec = session.duration_minutes * 60;
  const [secondsLeft, setSecondsLeft] = useState<number>(totalSec);

  useEffect(() => {
    const t = window.setInterval(() => setSecondsLeft((s) => (s > 0 ? s - 1 : 0)), 1000);
    return () => window.clearInterval(t);
  }, []);

  const lTotal = useMemo(() => totalQuestions(session.listening_section), [session.listening_section]);
  const rTotal = useMemo(() => totalQuestions(session.reading_section), [session.reading_section]);
  const lFilled = useMemo(() => countFilled(session.listening_section, lAns), [session.listening_section, lAns]);
  const rFilled = useMemo(() => countFilled(session.reading_section, rAns), [session.reading_section, rAns]);
  const grandTotal = lTotal + rTotal;
  const grandFilled = lFilled + rFilled;
  const minRequired = Math.ceil(grandTotal * session.min_answered_ratio);
  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;

  return (
    <div className="space-y-4">
      <div className="sticky top-2 z-20 bg-white/95 backdrop-blur-sm rounded-2xl border border-zinc-200 px-4 py-3 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setStep("listening")}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold cursor-pointer ${
              step === "listening" ? "bg-[#932120] text-white" : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
            }`}
          >
            <Headphones className="w-3.5 h-3.5" /> 1. Listening ({lFilled}/{lTotal})
          </button>
          <button
            type="button"
            onClick={() => setStep("reading")}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold cursor-pointer ${
              step === "reading" ? "bg-[#932120] text-white" : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"
            }`}
          >
            <BookOpen className="w-3.5 h-3.5" /> 2. Reading ({rFilled}/{rTotal})
          </button>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-100 font-bold text-zinc-800 tabular-nums">
            <Clock className="w-3.5 h-3.5 text-[#932120]" /> {String(mins).padStart(2, "0")}:{String(secs).padStart(2, "0")}
          </span>
          <span className="font-semibold text-zinc-600 tabular-nums">
            Đã làm: <strong className={grandFilled >= minRequired ? "text-emerald-700" : "text-amber-700"}>{grandFilled}/{grandTotal}</strong> (tối thiểu {minRequired})
          </span>
          <button
            type="button"
            disabled={submitting || grandFilled < minRequired}
            onClick={() => onSubmit(lAns, rAns, Math.max(0, totalSec - secondsLeft))}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold cursor-pointer disabled:opacity-50"
          >
            {submitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Send className="w-3.5 h-3.5" />}
            <span>Nộp &amp; Chấm ngay</span>
          </button>
        </div>
      </div>

      {step === "listening" ? (
        <div className="bg-white rounded-3xl border border-zinc-200 p-5 sm:p-6 shadow-xs space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base sm:text-lg font-black text-zinc-900">
                Listening Placement: {session.listening_section.test_title} — Part {session.listening_section.order_no}
              </h2>
              <p className="text-xs text-zinc-500">Nghe đoạn hội thoại/bài giảng bên dưới và trả lời {lTotal} câu hỏi.</p>
            </div>
            <button type="button" onClick={() => setStep("reading")} className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-zinc-100 hover:bg-zinc-200 text-xs font-bold text-zinc-800 cursor-pointer">
              <span>Sang Reading</span> <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          {session.listening_section.audio_key && (
            <div className="p-3 rounded-2xl bg-amber-50/60 border border-amber-200">
              <audio controls preload="metadata" src={session.listening_section.audio_key} className="w-full" />
            </div>
          )}
          <div className="space-y-4">
            {session.listening_section.question_groups.map((g) => (
              <QuestionGroupCard key={g.id} group={g} answers={lAns} onSet={(qid, val) => setLAns((p) => ({ ...p, [qid]: val }))} />
            ))}
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-white rounded-3xl border border-zinc-200 p-5 sm:p-6 shadow-xs lg:max-h-[75vh] lg:overflow-y-auto space-y-3">
            <div className="flex items-center justify-between gap-2 border-b border-zinc-100 pb-3">
              <div>
                <h2 className="text-base font-black text-zinc-900">{session.reading_section.test_title} — Passage {session.reading_section.order_no}</h2>
                {session.reading_section.title && <p className="text-xs font-bold text-[#932120]">{session.reading_section.title}</p>}
              </div>
              <button type="button" onClick={() => setStep("listening")} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-zinc-100 text-xs font-bold text-zinc-700 cursor-pointer">
                <ArrowLeft className="w-3 h-3" /> Listening
              </button>
            </div>
            <div
              className="prose prose-sm max-w-none text-zinc-800 leading-relaxed whitespace-pre-line"
              dangerouslySetInnerHTML={{ __html: sanitizeHtml(session.reading_section.passage_text || "") }}
            />
          </div>
          <div className="bg-white rounded-3xl border border-zinc-200 p-5 sm:p-6 shadow-xs lg:max-h-[75vh] lg:overflow-y-auto space-y-4">
            <h3 className="text-sm font-black text-zinc-900">Câu hỏi Reading ({rFilled}/{rTotal})</h3>
            {session.reading_section.question_groups.map((g) => (
              <QuestionGroupCard key={g.id} group={g} answers={rAns} onSet={(qid, val) => setRAns((p) => ({ ...p, [qid]: val }))} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
