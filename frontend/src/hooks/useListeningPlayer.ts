"use client";

import { useState, useRef, useEffect, useCallback } from "react";

interface UseListeningPlayerProps {
  audioUrl?: string;
  sectionKey?: string;
  defaultDuration?: number;
  autoPlayOnSectionChange?: boolean;
  onEnded?: () => void;
  /** Thi thử: audio chạy theo giờ thật, không nghe lại được. Bỏ trống ở Luyện tập. */
  livePlayback?: {
    /** sectionKey -> lúc section bắt đầu phát (ms), đọc một lần lúc mở phòng thi. */
    startedAtMs: Record<string, number>;
    /** Gọi đúng một lần khi một section bắt đầu phát lần đầu. */
    onFirstPlay: (sectionKey: string) => void;
  };
}

export function useListeningPlayer({
  audioUrl,
  sectionKey,
  defaultDuration = 450,
  autoPlayOnSectionChange = false,
  onEnded,
  livePlayback,
}: UseListeningPlayerProps) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const savedTimeBySectionRef = useRef<Record<string, number>>({});
  const currentKey = sectionKey || audioUrl || "default";
  const activeKeyRef = useRef<string>(currentKey);
  const pendingSeekRef = useRef<number | null>(null);
  const playbackSpeedRef = useRef<number>(1.0);
  const shouldAutoPlayRef = useRef<boolean>(false);
  const autoPlayOnSectionChangeRef = useRef<boolean>(autoPlayOnSectionChange);
  const onEndedRef = useRef(onEnded);
  const mountedRef = useRef<boolean>(false);
  const isLive = Boolean(livePlayback);
  const liveStartRef = useRef<Record<string, number>>({ ...livePlayback?.startedAtMs });
  const onFirstPlayRef = useRef(livePlayback?.onFirstPlay);

  useEffect(() => {
    onFirstPlayRef.current = livePlayback?.onFirstPlay;
  }, [livePlayback?.onFirstPlay]);

  useEffect(() => {
    autoPlayOnSectionChangeRef.current = autoPlayOnSectionChange;
  }, [autoPlayOnSectionChange]);

  useEffect(() => {
    onEndedRef.current = onEnded;
  }, [onEnded]);

  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [isBuffering, setIsBuffering] = useState<boolean>(false);
  const [audioError, setAudioError] = useState<string | null>(null);
  const [currentTime, setCurrentTime] = useState<number>(0);
  const [duration, setDuration] = useState<number>(defaultDuration);
  const [playbackSpeed, setPlaybackSpeed] = useState<number>(1.0);
  const [isMuted, setIsMuted] = useState<boolean>(false);
  const [volume, setVolume] = useState<number>(1.0);

  useEffect(() => {
    if (defaultDuration > 0) {
      setDuration(defaultDuration);
    }
  }, [defaultDuration]);

  // Preserve each section's playback position when switching Section tabs
  useEffect(() => {
    const audio = audioRef.current;
    const prevKey = activeKeyRef.current;
    const isSectionSwitch = mountedRef.current && prevKey !== currentKey;
    mountedRef.current = true;

    if (audio && prevKey !== currentKey) {
      savedTimeBySectionRef.current[prevKey] = audio.currentTime || 0;
    }
    activeKeyRef.current = currentKey;

    const savedTime = savedTimeBySectionRef.current[currentKey] || 0;
    pendingSeekRef.current = savedTime > 0 ? savedTime : null;

    if (!audio) return;

    audio.pause();
    setIsPlaying(false);
    setAudioError(null);
    setIsBuffering(Boolean(audioUrl));
    setCurrentTime(savedTime);
    shouldAutoPlayRef.current = Boolean(autoPlayOnSectionChangeRef.current && audioUrl && isSectionSwitch);

    if (audioUrl) {
      audio.src = audioUrl;
      audio.load();
    } else {
      setIsBuffering(false);
    }
  }, [audioUrl, currentKey]);

  /** Thi thử, section đã từng phát: vị trí audio theo giờ thật (giây); chưa phát hoặc Luyện tập: null. */
  const livePosition = useCallback((): number | null => {
    const startedAt = isLive ? liveStartRef.current[activeKeyRef.current] : undefined;
    return startedAt === undefined ? null : Math.max(0, (Date.now() - startedAt) / 1000);
  }, [isLive]);

  const markPlaying = useCallback(() => {
    setIsPlaying(true);
    const key = activeKeyRef.current;
    if (!isLive || liveStartRef.current[key] !== undefined) return;
    liveStartRef.current[key] = Date.now() - (audioRef.current?.currentTime || 0) * 1000;
    onFirstPlayRef.current?.(key);
  }, [isLive]);

  const togglePlay = useCallback(() => {
    const audio = audioRef.current;
    if (!audio || !audioUrl) return;

    if (isPlaying) {
      audio.pause();
      savedTimeBySectionRef.current[activeKeyRef.current] = audio.currentTime || 0;
      setIsPlaying(false);
    } else {
      setAudioError(null);
      // Tải lại trang: nghe tiếp theo giờ thật. Vượt quá độ dài file thì trình duyệt tự báo ended.
      const live = livePosition();
      if (live !== null) audio.currentTime = live;
      audio.playbackRate = playbackSpeedRef.current;
      audio
        .play()
        .then(() => {
          markPlaying();
          setIsBuffering(false);
        })
        .catch((err) => {
          console.warn("Audio play prevented or error:", err);
          setIsPlaying(false);
          setIsBuffering(false);
          setAudioError("Không phát được âm thanh. Vui lòng bấm Play lại.");
        });
    }
  }, [isPlaying, audioUrl, livePosition, markPlaying]);

  const seek = useCallback(
    (timeInSeconds: number) => {
      const audio = audioRef.current;
      if (!audio) return;
      const clamped = Math.max(0, Math.min(timeInSeconds, duration || defaultDuration || 450));
      audio.currentTime = clamped;
      savedTimeBySectionRef.current[activeKeyRef.current] = clamped;
      setCurrentTime(clamped);
    },
    [duration, defaultDuration]
  );

  const rewind = useCallback((seconds: number = 5) => {
    const audio = audioRef.current;
    if (!audio) return;
    const target = Math.max(0, audio.currentTime - seconds);
    audio.currentTime = target;
    savedTimeBySectionRef.current[activeKeyRef.current] = target;
    setCurrentTime(target);
  }, []);

  const forward = useCallback(
    (seconds: number = 5) => {
      const audio = audioRef.current;
      if (!audio) return;
      const maxDur = (audio.duration && !isNaN(audio.duration) ? audio.duration : duration) || defaultDuration || 450;
      const target = Math.min(maxDur, audio.currentTime + seconds);
      audio.currentTime = target;
      savedTimeBySectionRef.current[activeKeyRef.current] = target;
      setCurrentTime(target);
    },
    [duration, defaultDuration]
  );

  const changeSpeed = useCallback((speed: number) => {
    playbackSpeedRef.current = speed;
    setPlaybackSpeed(speed);
    if (audioRef.current) {
      audioRef.current.playbackRate = speed;
    }
  }, []);

  const changeVolume = useCallback(
    (val: number) => {
      const clamped = Math.max(0, Math.min(1, val));
      setVolume(clamped);
      if (audioRef.current) {
        audioRef.current.volume = clamped;
        if (clamped > 0 && isMuted) {
          audioRef.current.muted = false;
          setIsMuted(false);
        }
      }
    },
    [isMuted]
  );

  const toggleMute = useCallback(() => {
    setIsMuted((prev) => {
      const next = !prev;
      if (audioRef.current) {
        audioRef.current.muted = next;
      }
      return next;
    });
  }, []);

  const handleTimeUpdate = useCallback(() => {
    if (audioRef.current) {
      const t = audioRef.current.currentTime;
      savedTimeBySectionRef.current[activeKeyRef.current] = t;
      setCurrentTime(t);
    }
  }, []);

  const handleLoadedMetadata = useCallback(() => {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.duration && !isNaN(audio.duration)) {
      setDuration(Math.round(audio.duration));
      const live = livePosition();
      if (live !== null && live >= audio.duration) {
        // Section đã phát hết trong lúc rời phòng thi: sang section kế tiếp
        pendingSeekRef.current = null;
        setIsBuffering(false);
        onEndedRef.current?.();
        return;
      }
      if (live !== null) pendingSeekRef.current = live;
      if (pendingSeekRef.current && pendingSeekRef.current < audio.duration) {
        audio.currentTime = pendingSeekRef.current;
        setCurrentTime(pendingSeekRef.current);
      }
    }
    pendingSeekRef.current = null;
    audio.playbackRate = playbackSpeedRef.current;
    setIsBuffering(false);
    setAudioError(null);
  }, [livePosition]);

  const handleCanPlay = useCallback(() => {
    setIsBuffering(false);
    setAudioError(null);
    const audio = audioRef.current;
    if (shouldAutoPlayRef.current && audio) {
      shouldAutoPlayRef.current = false;
      audio.playbackRate = playbackSpeedRef.current;
      audio
        .play()
        .then(markPlaying)
        .catch(() => {
          setIsPlaying(false);
        });
    }
  }, [markPlaying]);

  const handleWaiting = useCallback(() => {
    setIsBuffering(true);
  }, []);

  const handleError = useCallback(() => {
    setIsPlaying(false);
    setIsBuffering(false);
    setAudioError("Lỗi tải file âm thanh. Vui lòng kiểm tra kết nối mạng.");
  }, []);

  const handleEnded = useCallback(() => {
    setIsPlaying(false);
    savedTimeBySectionRef.current[activeKeyRef.current] = 0;
    setCurrentTime(0);
    onEndedRef.current?.();
  }, []);

  return {
    audioRef,
    isPlaying,
    isBuffering,
    audioError,
    currentTime,
    duration: duration || defaultDuration,
    playbackSpeed,
    isMuted,
    volume,
    togglePlay,
    seek,
    rewind,
    forward,
    changeSpeed,
    changeVolume,
    toggleMute,
    audioEventHandlers: {
      onTimeUpdate: handleTimeUpdate,
      onLoadedMetadata: handleLoadedMetadata,
      onCanPlay: handleCanPlay,
      onWaiting: handleWaiting,
      onError: handleError,
      onEnded: handleEnded,
    },
  };
}
