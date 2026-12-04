"use client";

import React, { useState, useRef, useEffect, useMemo } from 'react';
import { CleanListeningDetailHeader } from '@/components/exam/result-detail/CleanListeningDetailHeader';
import { CleanListeningAudioBar } from '@/components/exam/result-detail/CleanListeningAudioBar';
import { CleanListeningTranscriptPane } from '@/components/exam/result-detail/CleanListeningTranscriptPane';
import { CleanListeningExerciseGroupsPane } from '@/components/exam/result-detail/CleanListeningExerciseGroupsPane';
import { CleanListeningDetailBottomBar } from '@/components/exam/result-detail/CleanListeningDetailBottomBar';
import { CleanListeningDetailSkeleton } from '@/components/exam/result-detail/CleanListeningDetailSkeleton';
import { CleanDetailErrorState } from '@/components/exam/result-detail/CleanDetailErrorState';
import { useAttemptListeningDetail } from '@/hooks/useAttemptListeningDetail';
import { useAuth } from '@/hooks/useAuth';

interface CleanListeningDetailViewProps {
  onBack?: () => void;
  onRetake: () => void;
  attemptId?: string;
  selectedParts?: string[];
}

export function CleanListeningDetailView({
  onBack,
  onRetake,
  attemptId,
  selectedParts
}: CleanListeningDetailViewProps) {
  const { user } = useAuth();
  const { data, loading, error } = useAttemptListeningDetail(attemptId);
  const [activeSectionIndex, setActiveSectionIndex] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [currentTime, setCurrentTime] = useState<number>(0);
  const [duration, setDuration] = useState<number>(0);
  const [playbackRate, setPlaybackRate] = useState<number>(1);
  const [isMuted, setIsMuted] = useState<boolean>(false);
  const [volume, setVolume] = useState<number>(1);
  const [activeQuestionNumber, setActiveQuestionNumber] = useState<number>(1);
  const [highlightedEvidenceText, setHighlightedEvidenceText] = useState<string | null>(null);
  const [highlightSeq, setHighlightSeq] = useState<number>(0);

  const audioRef = useRef<HTMLAudioElement>(null);
  const rawSections = data?.sections || [];
  const rawQuestions = data?.questions || [];
  const rawGroups = data?.exercise_groups || [];

  const { filteredSections, filteredQuestions, filteredExerciseGroups } = useMemo(() => {
    if (!selectedParts?.length) return { filteredSections: rawSections, filteredQuestions: rawQuestions, filteredExerciseGroups: rawGroups };
    const partNums = selectedParts.map(Number);
    const s = rawSections.filter((sec) => partNums.includes(sec.section_number));
    const q = rawQuestions.filter((que) => partNums.includes(que.section_number));
    const g = rawGroups.filter((grp) => partNums.includes(grp.section_number));
    return {
      filteredSections: s.length > 0 ? s : rawSections,
      filteredQuestions: q.length > 0 ? q : rawQuestions,
      filteredExerciseGroups: g.length > 0 ? g : rawGroups,
    };
  }, [rawSections, rawQuestions, rawGroups, selectedParts]);

  const currentSection = filteredSections[activeSectionIndex] || filteredSections[0] || {
    section_number: 1, title: 'Part 1', audio_url: '', duration_seconds: 450, transcript_utterances: []
  };

  const currentSectionQuestions = filteredQuestions.filter(q => q.section_number === currentSection.section_number);
  const currentExerciseGroups = filteredExerciseGroups.filter(eg => eg.section_number === currentSection.section_number);

  const getSectionScoreText = (sectionNum: number) => {
    const qList = filteredQuestions.filter(q => q.section_number === sectionNum);
    return `${qList.filter(q => q.is_correct).length}/${qList.length} Questions`;
  };

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      setIsPlaying(false);
      setCurrentTime(0);
      audioRef.current.load();
    }
    if (currentSectionQuestions.length > 0) {
      setActiveQuestionNumber(currentSectionQuestions[0].question_number);
      setHighlightedEvidenceText(null);
    }
  }, [activeSectionIndex, currentSection.section_number]);

  const togglePlay = () => {
    if (!audioRef.current) return;
    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      audioRef.current.play().catch(e => console.error("Audio error:", e));
      setIsPlaying(true);
    }
  };

  const handleSeek = (e: React.ChangeEvent<HTMLInputElement>) => {
    const time = parseFloat(e.target.value);
    setCurrentTime(time);
    if (audioRef.current) audioRef.current.currentTime = time;
  };

  const handleVolumeChange = (newVol: number) => {
    setVolume(newVol);
    if (audioRef.current) {
      audioRef.current.volume = newVol;
      if (newVol > 0 && isMuted) {
        audioRef.current.muted = false;
        setIsMuted(false);
      }
    }
  };

  const handleSelectQuestion = (num: number) => {
    setActiveQuestionNumber(num);
    const targetQ = currentSectionQuestions.find((q) => q.question_number === num);
    setHighlightedEvidenceText(targetQ?.evidence_text ?? null);
  };

  const handleSelectEvidence = (text: string, questionNumber?: number) => {
    if (typeof questionNumber === 'number') {
      setActiveQuestionNumber(questionNumber);
    }
    setHighlightedEvidenceText(text);
    setHighlightSeq((s) => s + 1);
  };

  const handlePlayAtTime = (seconds: number) => {
    const audio = audioRef.current;
    if (!audio) return;
    const seekAndPlay = () => {
      audio.currentTime = Math.max(0, seconds);
      setCurrentTime(Math.max(0, seconds));
      audio.play().then(() => setIsPlaying(true)).catch(console.error);
    };
    if (audio.readyState >= 1) {
      seekAndPlay();
    } else {
      audio.addEventListener("loadedmetadata", seekAndPlay, { once: true });
      audio.load();
    }
  };

  const formatAudioTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  if (loading) return <CleanListeningDetailSkeleton />;

  if (error || !data) {
    return (
      <CleanDetailErrorState
        message={error || "Không có dữ liệu chi tiết cho bài làm này."}
        onBack={onBack}
      />
    );
  }

  const calculatedCorrectCount = filteredQuestions.filter(q => q.is_correct).length;

  return (
    <div className="flex flex-col h-dvh w-full bg-zinc-100 overflow-hidden">
      <CleanListeningDetailHeader testId={data.test_id} onRetake={onRetake} onBack={onBack} />

      <CleanListeningAudioBar
        audioRef={audioRef}
        audioUrl={currentSection.audio_url}
        isPlaying={isPlaying}
        currentTime={currentTime}
        duration={duration}
        fallbackDuration={currentSection.duration_seconds}
        playbackRate={playbackRate}
        isMuted={isMuted}
        volume={volume}
        onVolumeChange={handleVolumeChange}
        onTogglePlay={togglePlay}
        onTimeUpdate={() => audioRef.current && setCurrentTime(audioRef.current.currentTime)}
        onLoadedMetadata={() => audioRef.current && setDuration(audioRef.current.duration || currentSection.duration_seconds)}
        onEnded={() => setIsPlaying(false)}
        onSeek={handleSeek}
        onRewind10={() => audioRef.current && (audioRef.current.currentTime = Math.max(0, currentTime - 10))}
        onForward10={() => audioRef.current && (audioRef.current.currentTime = Math.min(duration || currentSection.duration_seconds, currentTime + 10))}
        onChangePlaybackRate={() => {
          const rates = [1, 1.25, 1.5, 0.8];
          const nextRate = rates[(rates.indexOf(playbackRate) + 1) % rates.length];
          setPlaybackRate(nextRate);
          if (audioRef.current) audioRef.current.playbackRate = nextRate;
        }}
        onToggleMute={() => {
          if (audioRef.current) {
            audioRef.current.muted = !isMuted;
            setIsMuted(!isMuted);
          }
        }}
        formatAudioTime={formatAudioTime}
      />

      <div className="flex-1 flex overflow-hidden">
        <CleanListeningTranscriptPane
          currentSection={currentSection}
          currentSectionQuestions={currentSectionQuestions}
          activeQuestionNumber={activeQuestionNumber}
          highlightedEvidenceText={highlightedEvidenceText}
          highlightSeq={highlightSeq}
          onSelectQuestion={handleSelectQuestion}
          onPlayAtTime={handlePlayAtTime}
        />

        <CleanListeningExerciseGroupsPane
          userName={user?.full_name || user?.email?.split('@')[0] || 'Học viên'}
          submittedAt={data.submitted_at}
          overallBand={data.overall_band}
          correctCount={calculatedCorrectCount}
          totalQuestions={filteredQuestions.length || 40}
          currentExerciseGroups={currentExerciseGroups}
          currentSectionQuestions={currentSectionQuestions}
          transcriptUtterances={currentSection.transcript_utterances}
          activeQuestionNumber={activeQuestionNumber}
          onSelectQuestion={handleSelectQuestion}
          onPlayAtTime={handlePlayAtTime}
          onSelectEvidenceText={handleSelectEvidence}
        />
      </div>

      <CleanListeningDetailBottomBar
        sections={filteredSections}
        activeSectionIndex={activeSectionIndex}
        onSelectSection={(idx) => setActiveSectionIndex(idx)}
        getSectionScoreText={getSectionScoreText}
      />
    </div>
  );
}
