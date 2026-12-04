// ============================================================
// Types dựa theo file api_design_specification.md
// và uml_system_specification_report.md
// ============================================================

// ---------- Auth & User ----------
export type UserRole = "learner" | "expert" | "admin";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  avatar_url: string | null;
  is_active: boolean;
  is_activated?: boolean;
  voice_consent_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface LearnerGoal {
  user_id: string;
  target_overall: number | null;
  target_listening: number | null;
  target_reading: number | null;
  target_writing: number | null;
  target_speaking: number | null;
  test_date: string | null;
  updated_at?: string | null;
}

export type ExpertTier = "probation" | "standard" | "high_performer" | "top_expert";

export interface ExpertPenaltyItem {
  id: string;
  expert_id: string;
  assignment_id?: string | null;
  reason: "sla_expired" | "high_decline_rate" | "admin_quality_flag" | string;
  severity: "warning" | "throttle" | "cooldown" | "suspended" | string;
  cooldown_until?: string | null;
  note?: string | null;
  waived_at?: string | null;
  waive_reason?: string | null;
  created_at: string;
}

export interface ExpertTierRequirement {
  label: string;
  current: string;
  ok: boolean;
}

export interface ExpertPerformanceSnapshot {
  id: string;
  period_start: string;
  period_end: string;
  completed_count: number;
  on_time_rate: number;
  early_sla_rate: number;
  completeness_first_pass_rate: number;
  avg_turnaround_hours: number | null;
  decline_rate: number;
  rubber_stamp_count: number;
  helpfulness_rate: number | null;
  helpfulness_count: number;
  tier: ExpertTier;
}

export interface ExpertRpsSummary {
  rps_score: number;
  rps_tier: "gold" | "standard" | "watchlist" | string;
  tier?: ExpertTier | string;
  tier_max_reviews?: number;
  completed_count?: number;
  on_time_rate?: number | null;
  early_sla_rate?: number | null;
  completeness_first_pass_rate?: number | null;
  avg_turnaround_hours?: number | null;
  decline_rate?: number;
  rubber_stamp_count?: number;
  helpfulness_rate?: number | null;
  helpfulness_count?: number;
  active_penalties_30d?: number;
  active_penalties?: ExpertPenaltyItem[];
  next_tier_requirements?: ExpertTierRequirement[];
  overdue_30d: number;
  penalty_level: number;
  completed_30d?: number;
  cooldown_until?: string | null;
  is_suspended_by_penalty?: boolean;
  consecutive_clean_reviews?: number;
  breakdown?: {
    sla_score: number;
    depth_score: number;
    consistency_score: number;
    speed_score: number;
    deduction: number;
  };
}

export interface ExpertPerformanceDetail extends ExpertRpsSummary {
  snapshots: ExpertPerformanceSnapshot[];
  tier_max_cap: Record<string, number>;
}

export interface ExpertProfile {
  user_id: string;
  email: string;
  full_name: string | null;
  avatar_url: string | null;
  is_available: boolean;
  max_active_reviews: number;
  bio: string | null;
  active_reviews_count: number;
  created_at: string | null;
  tier?: ExpertTier | string;
  tier_max_reviews?: number;
  cooldown_until?: string | null;
  consecutive_clean_reviews?: number;
  is_suspended_by_penalty?: boolean;
  rps_summary?: ExpertRpsSummary | null;
  performance_summary?: ExpertRpsSummary | null;
}


// ---------- Topics (Đề thi) ----------
export type TaskType = "task1" | "task2";
export type Difficulty = "easy" | "medium" | "hard";

// ---------- Essays (Bài viết) ----------
export type EssayStatus = "pending" | "evaluating" | "completed" | "failed" | "rejected";

export interface Essay {
  id: string;
  user_id: string;
  topic_id: string | null;
  content: string;
  word_count: number;
  status: EssayStatus;
  task_id: string | null;
  submitted_at: string;
  evaluated_at: string | null;
}

// ---------- Criteria & Annotations ----------
export interface CriteriaDetail {
  sub_criteria?: Record<string, string>;
  sub_levels?: Record<string, string>;        // spec 006: needs_work | fair | good | very_good | excellent
  feedback: {
    strengths: string[];
    areas_to_improve: string[];
  };
}

export interface CriteriaAnalysis {
  task_response: CriteriaDetail;
  coherence_cohesion: CriteriaDetail;
  lexical_resource: CriteriaDetail;
  grammar_accuracy: CriteriaDetail;
}

export interface InlineAnnotation {
  id: string;
  type: 'error' | 'upgrade' | 'logic_issue' | 'strength';
  category: 'TR' | 'CC' | 'LR' | 'GRA';
  title?: string;
  original_text: string;
  corrected_text: string | null;
  explanation: string;
  recommendation?: string | null;
  position_start: number;
  position_end: number;
}

// ---------- Evaluation Results (Kết quả chấm điểm từ API) ----------
export interface EvaluationResultDetail {
  overall_band: number;
  task_response_score: number;
  coherence_cohesion_score: number;
  lexical_resource_score: number;
  grammar_accuracy_score: number;
  overall_upgraded_essay: string | null;
  criteria_analysis: CriteriaAnalysis;
  is_score_overridden: boolean;
  evaluator_type?: "ai" | "expert" | string;
  expert_feedback?: string | null;
  ai_evaluation?: { overall_band: number } | null;
  expert_review?: { overall_band: number; feedback?: string | null } | null;
  sample_essay?: string | null;
  key_point_check?: KeyPointCheck | null;
  chart_source?: "answer_key" | "image" | null;
}

// Spec 006: danh sách ý chính Task 1 so với đáp án đã duyệt
export interface KeyPointFigure { series: string; label: string; value: number; wrong?: boolean }
export interface KeyPointCheck {
  total: number;
  covered: number;
  accurate: number;
  items: { id: string; statement: string; covered: boolean; accurate: boolean | null;
           expected: KeyPointFigure[]; stated: KeyPointFigure[] }[];
}

export interface SiblingEssayItem {
  essay_id: string;
  task_no: 1 | 2 | number;
  task_type: string;
  word_count: number;
}

// ---------- Frontend UI Types ----------
// Dùng nội bộ cho các component UI sau khi đã map từ API data
export interface GradingResult {
  essay_id: string;
  attempt_id?: string | null;
  test_id?: string | null;
  test_title?: string | null;
  task_no: 1 | 2;
  task_type: string;
  task_prompt: string;
  chart_image_url: string | null;
  prompt_category?: string | null;
  min_words: number;
  status: string;
  content: string;
  word_count: number;
  overall_upgraded_essay: string;
  is_score_overridden?: boolean;
  evaluator_type?: "ai" | "expert" | string;
  expert_feedback?: string | null;
  ai_evaluation?: { overall_band: number } | null;
  expert_review?: { overall_band: number; feedback?: string | null } | null;
  sibling_essays?: SiblingEssayItem[];
  scores: {
    overall_band: number;
    task_response: number;
    coherence_cohesion: number;
    lexical_resource: number;
    grammatical_range_and_accuracy: number;
  };
  criteria_analysis: CriteriaAnalysis;
  inline_annotations: InlineAnnotation[];
  sample_essay?: string | null;
  key_point_check?: KeyPointCheck | null;
}

// ---------- API Response Shapes ----------
// Response từ API 2: GET /api/v1/essays/{id}/results
export interface EssayResultsResponse {
  meta: { code: number; message: string };
  data: {
    essay: Pick<Essay, "id" | "content" | "word_count" | "status" | "evaluated_at"> & {
      attempt_id?: string | null;
      test_id?: string | null;
      test_title?: string | null;
      task_no?: number;
      task_type?: string;
      task_prompt?: string;
      chart_image_url?: string | null;
      prompt_category?: string | null;
      min_words?: number;
    };
    result: EvaluationResultDetail | null;
    inline_annotations: InlineAnnotation[] | null;
    sibling_essays?: SiblingEssayItem[];
    trace_info?: { phoenix_trace_url: string }; // Chỉ Admin thấy
  };
}

// Response từ API 4: GET /api/v1/users/me/progress
export interface UserProgress {
  total_essays: number;
  avg_overall_band: number;
  avg_tr_score: number;
  avg_cc_score: number;
  avg_lr_score: number;
  avg_gra_score: number;
  best_overall_band: number;
  last_submission_at: string | null;
}


// ---------- Expert Review Workflow Types (BR-11, BR-15, BR-16, BR-20) ----------
export interface LearnerQuota {
  week_start: string;
  mock_quota: number;
  mock_used: number;
  mock_reserved: number;
  mock_remaining: number;
  practice_quota: number;
  practice_used: number;
  practice_remaining: number;
  school_weekly_capacity: number;
  school_capacity_left: number;
  can_reserve_mock: boolean;
  can_request_practice: boolean;
}

export interface ExpertAssignment {
  id: string;
  request_id: string;
  attempt_id: string;
  expert_id: string;
  skill: 'writing' | 'speaking';
  source: 'mock' | 'practice';
  test_title: string;
  learner_name?: string | null;
  learner_email?: string | null;
  assigned_at: string;
  started_at: string | null;
  due_at: string;
  ended_at: string | null;
  end_reason: string | null;
  note: string | null;
  evaluation_id: string | null;
  can_decline: boolean;
  remaining_hours: number;
}

export interface WorkspaceTaskItem {
  essay_id: string;
  section_id: string;
  task_no?: number;
  task_type: 'task1' | 'task2';
  prompt_category?: string | null;
  task_prompt: string;
  chart_image_key: string | null;
  chart_image_url?: string | null;
  min_words: number;
  content: string;
  word_count: number;
}

export interface SpeakingEditItem {
  kind: 'replace' | 'unnecessary' | 'missing';
  criterion: 'GRA' | 'LR';
  category: string;
  original: string;
  corrected: string;
  explanation: string;
  start: number;
  end: number;
}

export interface SpeakingStrengthItem {
  group: 'collocation' | 'linking' | 'topic_word' | 'complex_structure';
  text: string;
  start: number;
  end: number;
}

export interface SpeakingPronunciationHintItem {
  word: string;
  start: number;
  end: number;
  start_sec: number;
  end_sec: number;
  accuracy: number;
}

export interface SpeakingQuestionAnalysis {
  question: string;
  relevance?: string;
  development?: string;
  strengths?: Array<{ point: string; evidence: string }>;
  issues?: Array<{ point: string; evidence: string; recommendation?: string }>;
  useful_language?: string[];
  upgraded_answer?: string;
}

export interface SpeakingPartOverride {
  part?: string;
  part_summary?: string;
  answers?: SpeakingQuestionAnalysis[];
}

export interface SpeakingDetailJson {
  change_reason?: string;
  parts?: Record<string, SpeakingPartOverride>;
  responses?: Record<
    string,
    {
      edits?: SpeakingEditItem[];
      strengths?: SpeakingStrengthItem[];
      pronunciation_hints?: SpeakingPronunciationHintItem[];
    }
  >;
  overall?: {
    priority_actions?: Array<{ focus: string; why: string; practice_activity: string }>;
    seven_day_plan?: Array<{ day: number; task: string }>;
  };
}

export interface SpeakingAiContext {
  speech_metrics?: Record<string, number> | null;
  pronunciation?: {
    band?: number;
    reliable?: boolean;
    reliability_notes?: string[];
    rubric_version?: string;
    word_confidence?: number;
    phoneme_usable?: boolean;
    phoneme_accuracy?: number;
    clear_word_ratio?: number;
    final_consonant_deletions?: number;
    th_substitutions?: number;
    words_possibly_mispronounced?: Array<{
      word: string;
      occurrences?: number;
      accuracy?: number;
      substitutions?: string[];
      missing?: string[];
    }>;
  } | null;
  coverage?: { answered: number; total: number; max_band: number | null; note: string | null } | null;
  intelligibility?: { max_band: number | null; note: string | null; clear_word_ratio?: number; phoneme_accuracy?: number } | null;
  length?: { note: string | null; word_count?: number; language_max?: number | null; fc_max?: number | null; part2_seconds?: number | null } | null;
  parts?: Record<string, SpeakingPartOverride> | null;
  overall?: {
    overall_summary?: string;
    priority_actions?: Array<{ focus: string; why: string; practice_activity: string }>;
    seven_day_plan?: Array<{ day: number; task: string }>;
    criteria_analysis?: Record<string, { summary?: string; key_strength?: string; key_weakness?: string }>;
  } | null;
  criteria_detail?: Record<string, unknown> | null;
}

export interface WorkspaceQuestionItem {
  response_id: string;
  question_id: string;
  part_number?: number;
  order_no: number;
  prompt: string;
  audio_key: string | null;
  audio_url?: string | null;
  audio_deleted?: boolean;
  duration_ms: number;
  transcript: string;
  metrics?: Record<string, number>;
  edits?: SpeakingEditItem[];
  strengths?: SpeakingStrengthItem[];
  pronunciation_hints?: SpeakingPronunciationHintItem[];
  analysis?: SpeakingQuestionAnalysis | null;
  part_summary?: string | null;
}

export interface CriterionScoreDetail {
  criterion_id: string;
  code: string;
  name: string;
  task_no: number;
  band: number;
  comment: string;
}

export interface WorkspaceAnnotation {
  id?: string;
  type: string;
  category: string;
  title?: string;
  original_text?: string;
  corrected_text?: string | null;
  explanation: string;
  start_pos?: number | null;
  end_pos?: number | null;
  essay_id?: string | null;
  response_id?: string | null;
  start_ms?: number | null;
  end_ms?: number | null;
}

export interface ExpertCompletenessRules {
  min_criteria_count: number;
  min_criterion_comment_chars: number;
  min_overall_feedback_chars: number;
  min_writing_annotations: number;
  exempt_annotation_band?: number;
  min_change_reason_chars?: number;
  min_study_tip_chars?: number;
  require_speaking_part_feedback: boolean;
}

export interface ExpertWorkspaceData {
  completeness_rules?: ExpertCompletenessRules;
  assignment: ExpertAssignment;
  attempt: {
    id: string;
    learner_id: string;
    skill: 'writing' | 'speaking';
    mode: 'mock' | 'practice';
    started_at: string;
    submitted_at: string;
    test_id: string;
    tests: { id: string; title: string; skill: string };
  };
  learner_target: {
    target_overall: number | null;
    target_writing: number | null;
    target_speaking: number | null;
    test_date: string | null;
  };
  content: {
    tasks?: WorkspaceTaskItem[];
    questions?: WorkspaceQuestionItem[];
  };
  speaking_ai_context?: SpeakingAiContext | null;
  criteria_definitions: Array<{
    id: string;
    code: string;
    name: string;
    skill: string;
    task_type?: string;
  }>;
  ai_evaluation: {
    evaluation: { id: string; overall_band: number; feedback: string; status?: string | null } | null;
    criteria: CriterionScoreDetail[];
    annotations: WorkspaceAnnotation[];
  };
  expert_draft: {
    evaluation: { id: string; overall_band: number | null; feedback: string; status: string; detail_json?: SpeakingDetailJson | null } | null;
    criteria: CriterionScoreDetail[];
    annotations: WorkspaceAnnotation[];
    detail_json?: SpeakingDetailJson | null;
    change_reason?: string | null;
  };
}
