"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  MapPin,
  Pause,
  Play,
  Rewind,
  RotateCcw,
  Sparkles,
  Volume2,
} from "lucide-react";
import type { WorkspaceAnnotation } from "@/types";

interface Props {
  responseId: string;
  playableSrc: string | null;
  audioDeleted?: boolean;
  fallbackDurationMs?: number;
  questionAnnotations: WorkspaceAnnotation[];
  externalSeek?: { sec: number; nonce: number } | null;
  externalPauseNonce?: number;
  onAddPin: (pin: WorkspaceAnnotation) => void;
}

const formatSec = (seconds: number) => {
  if (!Number.isFinite(seconds) || seconds < 0) return "00:00";
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
};

export function ExpertSpeakingAudioPlayer({
  responseId,
  playableSrc,
  audioDeleted,
  fallbackDurationMs,
  questionAnnotations,
  externalSeek,
  externalPauseNonce = 0,
  onAddPin,
}: Props) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const pinFormRef = useRef<HTMLDivElement | null>(null);

  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [playbackRate, setPlaybackRate] = useState<number>(1);
  const [audioError, setAudioError] = useState<string | null>(null);

  const [showPinForm, setShowPinForm] = useState(false);
  const [pinCategory, setPinCategory] = useState<"P" | "FC" | "LR" | "GRA">("P");
  const [pinCorrected, setPinCorrected] = useState("");
  const [pinExplanation, setPinExplanation] = useState("");

  const fallbackSec = fallbackDurationMs ? fallbackDurationMs / 1000 : 0;
  const effectiveDuration = Number.isFinite(duration) && duration > 0 ? duration : fallbackSec;

  useEffect(() => {
    setIsPlaying(false);
    setCurrentTime(0);
    setDuration(0);
    setAudioError(null);
    setShowPinForm(false);
  }, [responseId]);

  useEffect(() => {
    if (audioRef.current) audioRef.current.playbackRate = playbackRate;
  }, [playbackRate, playableSrc]);

  useEffect(() => {
    if (externalPauseNonce > 0 && audioRef.current && !audioRef.current.paused) {
      audioRef.current.pause();
      setIsPlaying(false);
    }
  }, [externalPauseNonce]);

  useEffect(() => {
    if (!externalSeek || !audioRef.current || !Number.isFinite(externalSeek.sec)) return;
    audioRef.current.currentTime = externalSeek.sec;
    setCurrentTime(externalSeek.sec);
  }, [externalSeek]);

  const togglePlay = () => {
    const audio = audioRef.current;
    if (!audio || !playableSrc) return;
    if (!audio.paused) {
      audio.pause();
      setIsPlaying(false);
    } else {
      audio.playbackRate = playbackRate;
      void audio.play().then(() => setIsPlaying(true)).catch(() => setIsPlaying(false));
    }
  };

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (e.code === "Space" && tag !== "TEXTAREA" && tag !== "INPUT" && tag !== "SELECT") {
        e.preventDefault();
        togglePlay();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  });

  const handleSeek = (sec: number) => {
    const clamped = Math.max(0, effectiveDuration > 0 ? Math.min(sec, effectiveDuration) : sec);
    if (audioRef.current && Number.isFinite(clamped)) {
      audioRef.current.currentTime = clamped;
      setCurrentTime(clamped);
    }
  };

  const openPinForm = () => {
    if (audioRef.current) audioRef.current.pause();
    setIsPlaying(false);
    setShowPinForm(true);
    setTimeout(() => {
      pinFormRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 50);
  };

  const handleSavePin = (e: React.FormEvent) => {
    e.preventDefault();
    const currentMs = Math.round(currentTime * 1000);
    onAddPin({
      id: `ann-audio-${Date.now()}`,
      type: "error",
      category: pinCategory,
      title: `${pinCategory}: Lỗi âm thanh tại ${formatSec(currentTime)}`,
      original_text: `Tại giây ${formatSec(currentTime)}`,
      corrected_text: pinCorrected.trim() || null,
      explanation: pinExplanation.trim() || `Nhận xét mốc ${formatSec(currentTime)}`,
      response_id: responseId,
      start_ms: currentMs,
      end_ms: currentMs + 1000,
    });
    setShowPinForm(false);
    setPinExplanation("");
    setPinCorrected("");
  };

  return (
    <div className="space-y-4">
      <div className="bg-white border border-zinc-200 rounded-2xl p-5 space-y-4 shadow-xs">
        <div className="flex items-center justify-between gap-3">
          <span className="text-xs font-bold text-zinc-800 flex items-center gap-1.5">
            <Volume2 className="w-4 h-4 text-[#932120]" />
            Bản ghi âm thí sinh <span className="hidden sm:inline text-zinc-400 font-medium">(Nhấn [Space] để Dừng / Phát)</span>
          </span>
          <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-lg bg-zinc-100 text-zinc-700 border border-zinc-200">
            {formatSec(currentTime)} / {formatSec(effectiveDuration)}
          </span>
        </div>

        {playableSrc ? (
          <audio
            ref={audioRef}
            src={playableSrc}
            preload="metadata"
            onTimeUpdate={() => {
              if (!audioRef.current) return;
              setCurrentTime(audioRef.current.currentTime);
              if (duration <= 0 && Number.isFinite(audioRef.current.duration) && audioRef.current.duration > 0) {
                setDuration(audioRef.current.duration);
              }
            }}
            onLoadedMetadata={() => {
              setAudioError(null);
              if (audioRef.current && Number.isFinite(audioRef.current.duration) && audioRef.current.duration > 0) {
                setDuration(audioRef.current.duration);
              } else if (fallbackSec > 0) {
                setDuration(fallbackSec);
              }
            }}
            onDurationChange={() => {
              if (audioRef.current && Number.isFinite(audioRef.current.duration) && audioRef.current.duration > 0) {
                setDuration(audioRef.current.duration);
              }
            }}
            onError={() => setAudioError("Không tải được file audio. Vui lòng thử tải lại trang.")}
            onEnded={() => setIsPlaying(false)}
          />
        ) : (
          <div className="text-xs text-red-600 flex items-center gap-1.5">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {audioDeleted ? "File audio đã hết hạn lưu trữ." : "Không tìm thấy đường dẫn audio hợp lệ cho câu hỏi này."}
          </div>
        )}
        {audioError && (
          <div className="text-xs text-red-600 flex items-center gap-1.5">
            <AlertCircle className="w-4 h-4 shrink-0" />
            {audioError}
          </div>
        )}

        <div className="pt-2 pb-1">
          <div className="relative w-full h-9 flex items-center group">
            <div className="w-full h-2.5 bg-zinc-200 rounded-full overflow-hidden relative shadow-inner">
              <div
                className="h-full bg-gradient-to-r from-[#932120] to-rose-500 rounded-full transition-[width] duration-75"
                style={{ width: `${effectiveDuration > 0 ? Math.min(100, (currentTime / effectiveDuration) * 100) : 0}%` }}
              />
            </div>
            <div
              className="pointer-events-none absolute top-1/2 -translate-y-1/2 -ml-2 w-4 h-4 rounded-full bg-white border-2 border-[#932120] shadow-md"
              style={{ left: `${effectiveDuration > 0 ? Math.min(100, (currentTime / effectiveDuration) * 100) : 0}%` }}
            />
            <input
              type="range"
              aria-label="Thanh tua audio bài nói"
              min={0}
              max={effectiveDuration > 0 ? effectiveDuration : 1}
              step={0.05}
              disabled={effectiveDuration <= 0}
              value={effectiveDuration > 0 ? Math.min(currentTime, effectiveDuration) : 0}
              onChange={(e) => handleSeek(Number(e.target.value))}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer disabled:cursor-not-allowed"
            />
            {effectiveDuration > 0 && questionAnnotations.filter((a) => a.start_ms != null).map((ann, i) => {
              const sec = (ann.start_ms || 0) / 1000;
              const pct = Math.min(100, Math.max(0, (sec / effectiveDuration) * 100));
              return (
                <button
                  key={ann.id || i}
                  type="button"
                  onClick={() => handleSeek(sec)}
                  style={{ left: `${pct}%` }}
                  className="absolute -top-2 -ml-2.5 w-5 h-5 rounded-full bg-rose-600 text-white flex items-center justify-center shadow-md hover:scale-125 transition-transform z-10 cursor-pointer"
                  title={`${ann.category} tại ${formatSec(sec)}: ${ann.explanation}`}
                >
                  <MapPin className="w-3 h-3" />
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={togglePlay}
              disabled={!playableSrc}
              aria-label={isPlaying ? "Tạm dừng audio" : "Phát audio"}
              className="w-10 h-10 rounded-full bg-[#932120] text-white flex items-center justify-center hover:bg-[#7a1a19] shadow-xs cursor-pointer disabled:opacity-45"
            >
              {isPlaying ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5 ml-0.5" />}
            </button>
            <button
              type="button"
              onClick={() => handleSeek(currentTime - 5)}
              disabled={!playableSrc}
              title="Tua lùi 5 giây"
              className="px-2 py-1.5 text-[11px] font-bold text-zinc-600 hover:text-zinc-900 rounded-lg hover:bg-zinc-100 inline-flex items-center gap-1 cursor-pointer disabled:opacity-45"
            >
              <Rewind className="w-3.5 h-3.5" /> -5s
            </button>
            <button
              type="button"
              onClick={() => handleSeek(0)}
              disabled={!playableSrc}
              title="Nghe lại từ đầu"
              className="p-2 text-zinc-500 hover:text-zinc-800 rounded-lg hover:bg-zinc-100 cursor-pointer disabled:opacity-45"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
            <div className="flex items-center gap-1 ml-1 bg-zinc-100 p-1 rounded-xl border border-zinc-200">
              {[1, 1.25, 1.5].map((rate) => (
                <button
                  key={rate}
                  type="button"
                  onClick={() => setPlaybackRate(rate)}
                  className={`px-2 py-1 rounded-lg text-[11px] font-bold cursor-pointer ${
                    playbackRate === rate ? "bg-white text-[#932120] shadow-2xs" : "text-zinc-500 hover:text-zinc-800"
                  }`}
                >
                  {rate}x
                </button>
              ))}
            </div>
          </div>

          <button
            type="button"
            onClick={openPinForm}
            className="px-4 py-2 bg-rose-50 hover:bg-rose-100 text-[#932120] border border-red-200 rounded-xl text-xs font-bold inline-flex items-center gap-1.5 shadow-2xs cursor-pointer"
          >
            <MapPin className="w-3.5 h-3.5" />
            Ghim lỗi tại {formatSec(currentTime)}
          </button>
        </div>
      </div>

      {showPinForm && (
        <div ref={pinFormRef} className="p-4 bg-red-50/40 border border-red-200 rounded-2xl space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-zinc-900 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-[#932120]" />
              Thêm nhận xét âm thanh tại mốc: <span className="font-mono text-[#932120]">{formatSec(currentTime)}</span>
            </span>
            <button type="button" onClick={() => setShowPinForm(false)} className="text-xs text-zinc-500 hover:text-zinc-800 cursor-pointer">
              Đóng
            </button>
          </div>
          <form onSubmit={handleSavePin} className="space-y-3">
            <div className="flex flex-wrap gap-2">
              {(["P", "FC", "LR", "GRA"] as const).map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setPinCategory(cat)}
                  className={`px-3 py-1 rounded-lg text-xs font-bold border cursor-pointer ${
                    pinCategory === cat ? "bg-[#932120] text-white border-[#932120]" : "bg-white text-zinc-700 border-zinc-200 hover:bg-zinc-50"
                  }`}
                >
                  {cat === "P" ? "P (Phát âm)" : cat === "FC" ? "FC (Trôi chảy)" : cat}
                </button>
              ))}
            </div>
            <div>
              <label className="block text-[11px] font-bold text-zinc-700 mb-1">Gợi ý phát âm / sửa từ:</label>
              <input
                type="text"
                value={pinCorrected}
                onChange={(e) => setPinCorrected(e.target.value)}
                placeholder="Ví dụ: Âm /θ/ đặt lưỡi giữa hai hàm răng..."
                className="w-full text-xs p-2 border border-zinc-300 rounded-lg bg-white focus:outline-none focus:ring-1 focus:ring-[#932120]"
              />
            </div>
            <div>
              <label className="block text-[11px] font-bold text-zinc-700 mb-1">Chi tiết nhận xét:</label>
              <textarea
                value={pinExplanation}
                onChange={(e) => setPinExplanation(e.target.value)}
                rows={2}
                required
                placeholder="Ví dụ: Thí sinh nuốt âm đuôi và ngập ngừng lâu..."
                className="w-full text-xs p-2 border border-zinc-300 rounded-lg bg-white focus:outline-none focus:ring-1 focus:ring-[#932120]"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowPinForm(false)} className="px-3 py-1.5 text-xs text-zinc-600 hover:bg-zinc-100 rounded-lg font-medium cursor-pointer">
                Hủy
              </button>
              <button type="submit" className="px-3.5 py-1.5 bg-[#932120] text-white text-xs font-bold rounded-lg hover:bg-[#7a1a19] shadow-xs cursor-pointer">
                Lưu ghim âm thanh
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
