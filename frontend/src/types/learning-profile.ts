import type {
  CriterionMasteryItem,
  MonthlyProgressionPoint,
  MonthlyScorecard,
  PersonalizedRoadmap,
  SkillDiagnosticBand,
  SkillScore,
} from "./learning-roadmap";

export * from "./learning-roadmap";

export interface HeatmapDay {
  day_of_week: string;
  date: string;
  minutes: number;
  is_future: boolean;
  is_frozen?: boolean;
}

export interface HeatmapWeek {
  week_index: number;
  month_label: string;
  days: HeatmapDay[];
  total_minutes: number;
}

export interface LearningProfileKPIs {
  total_time_hours: number;
  total_time_minutes: number;
  total_cups: number;
  total_tests_taken: number;
  total_exercises_studied: number;
}

export type BaselineSource =
  | "unmeasured"
  | "placement_test"
  | "auto_first_valid"
  | "admin_verified"
  | "legacy_self_reported";

export interface LearningProfileGoals {
  input_band: number | null;
  baseline_source?: BaselineSource;
  baseline_verified_at?: string | null;
  baseline_listening?: number | null;
  baseline_reading?: number | null;
  baseline_writing?: number | null;
  baseline_speaking?: number | null;
  baseline_needs_calibration?: boolean;
  placement_enabled?: boolean;
  can_retake_placement?: boolean;
  /** Overall theo BR-02; null khi chưa đủ band 4 kỹ năng */
  predicted_band: number | null;
  target_band: number;
  target_listening?: number;
  target_reading?: number;
  target_writing?: number;
  target_speaking?: number;
  confidence_label?: string;
  waiting_expert_count?: number;
  progress_percent: number;
  /** null khi Learner chưa chọn ngày thi */
  test_date: string | null;
  goal_set?: boolean;
}

export type JourneySkill = "listening" | "reading" | "writing" | "speaking";

/** Band hiện tại 1 kỹ năng (BR-12, spec 005) */
export interface CurrentSkillBand {
  band: number | null;
  source: "mock" | "practice" | "none";
  attempts_used: number;
  low_confidence: boolean;
  target: number | null;
  gap: number | null;
}

export type CurrentBands = Record<JourneySkill, CurrentSkillBand> & { overall: number | null };

export interface ExamCountdown {
  test_date: string | null;
  days_left: number | null;
  date_passed: boolean;
}

export interface NextStepSuggestion {
  kind: "diagnostic" | "part" | "test" | "mock" | "practice";
  skill: JourneySkill;
  /** null với gợi ý Mock: hệ thống chọn đề ngẫu nhiên khi bắt đầu */
  test_id: string | null;
  test_title: string | null;
  mode: "practice" | "mock";
  parts: number[];
  question_type: string | null;
  predicted_correct: number | null;
  last_done_at: string | null;
}

export interface NextStepWeakSpot {
  kind: "question_type" | "criterion";
  key: string;
  label: string;
  value: number;
  answered: number | null;
  comment: string | null;
  prompt_type: string | null;
}

/** Thẻ "Bước tiếp theo" (BR-17, ADR-23) */
export interface LearnerNextStep {
  goal_set: boolean;
  priority_skill?: JourneySkill | null;
  reason?: string;
  weak_spot?: NextStepWeakSpot | null;
  suggestions?: NextStepSuggestion[];
  exam_days_left?: number | null;
  impression_id?: string | null;
}

export type ResearchConsentState = "none" | "consented" | "withdrawn";

export interface ResearchConsentStatus {
  status: ResearchConsentState;
  consent_version: string;
  experiment_active: boolean;
}

export interface ResearchConsentActionPayload {
  action: "accept" | "withdraw";
  consent_version: string;
}

export interface DonutItem {
  name: string;
  value: number;
  color: string;
}

export interface StudyMilestone {
  id: string;
  band_target: number;
  title: string;
  total_cups_earned: number;
  max_cups: number;
  completed_units: number;
  total_units: number;
  is_active: boolean;
  progress_percent: number;
  next_test_id?: string | null;
}

export interface DashboardStats {
  total_submissions: number;
  avg_band: number;
  best_band: number;
  last_activity_date: string;
}

export interface RecentSubmissionItem {
  id: string;
  type: 'essay' | 'test' | string;
  title: string;
  skill?: string;
  mode?: string;
  raw_score?: number | null;
  total_questions?: number | null;
  date: string;
  status: string;
  band: number | null;
  link: string;
}

export interface AdaptiveStreakData {
  current_streak: number;
  longest_streak: number;
  mode: 'standard' | 'sprint' | string;
  daily_target_minutes: number;
  days_until_exam: number | null;
  last_active_date?: string | null;
  today_minutes: number;
  today_completed: number;
  today_met: boolean;
  today_progress_pct: number;
  today_invalid_attempts?: number;
  today_blocked_reason?: string | null;
  freezes_earned: number;
  freezes_used: number;
  freezes_remaining: number;
  max_freezes_per_month: number;
  frozen_dates?: string[];
  weekly_goal_days?: number;
  weekly_completed_days?: number;
  reminder_enabled?: boolean;
  hours_until_midnight_vn?: number;
  can_repair?: boolean;
  broken_streak_backup?: number;
  repair_deadline_at?: string | null;
  repair_progress?: {
    completed: number;
    required: number;
  };
  grace_recovery?: {
    eligible: boolean;
    recovered_today?: boolean;
    recoverable_streak: number;
    bonus_days?: number;
    requirement?: string | null;
  };
}

export interface StreakSummaryData {
  current_streak: number;
  longest_streak: number;
  mode: 'standard' | 'sprint' | string;
  daily_target_minutes: number;
  days_until_exam: number | null;
  today_met: boolean;
  today_minutes: number;
  today_completed: number;
  today_invalid_attempts?: number;
  today_blocked_reason?: string | null;
  freezes_remaining: number;
  max_freezes_per_month: number;
  weekly_goal_days: number;
  weekly_completed_days: number;
  reminder_enabled: boolean;
  hours_until_midnight_vn: number;
  can_repair: boolean;
  broken_streak_backup: number;
  repair_deadline_at: string | null;
  repair_progress: { completed: number; required: number };
  equipped_badge?: EquippedBadgeSummary | null;
}

export interface EquippedBadgeSummary {
  id: string;
  pillar: 'streak' | 'mastery' | 'breakthrough' | string;
  tier: 'bronze' | 'silver' | 'gold' | string;
  title: string;
}

export interface StudyPlanUpdatePayload {
  weekly_goal_days?: 3 | 5 | 7;
  reminder_enabled?: boolean;
}

export interface LearnerBadgeItem {
  id: string;
  pillar: 'streak' | 'mastery' | 'breakthrough' | string;
  tier: 'bronze' | 'silver' | 'gold' | string;
  title: string;
  description: string;
  current_value: number;
  target_value: number;
  progress_pct: number;
  unlocked: boolean;
}

export interface LearnerBadgesData {
  summary: {
    unlocked_count: number;
    total_count: number;
    gold_count: number;
    silver_count: number;
    bronze_count: number;
  };
  badges: LearnerBadgeItem[];
  equipped_badge_id?: string | null;
  equipped_badge?: EquippedBadgeSummary | null;
}

export interface LearningProfileOverviewData {
  kpis: LearningProfileKPIs;
  dashboard_stats?: DashboardStats;
  recent_submissions?: RecentSubmissionItem[];
  goals: LearningProfileGoals;
  study_milestones?: StudyMilestone[];
  skill_diagnostics?: Record<string, SkillDiagnosticBand>;
  roadmap?: PersonalizedRoadmap;
  monthly_progression?: MonthlyProgressionPoint[];
  monthly_scorecard?: MonthlyScorecard;
  radar_data: SkillScore[];
  donut_data: DonutItem[];
  heatmap_weeks: HeatmapWeek[];
  adaptive_streak?: AdaptiveStreakData;
  badges?: LearnerBadgesData;
  current_bands?: CurrentBands;
  exam?: ExamCountdown;
}

export interface WeeklySkillStat {
  average: number | null;
  completed_tests: number;
  delta: number | null;
}

export interface TestScoreTracking {
  id: string;
  testNumber: number;
  listening?: number;
  reading?: number;
  writing?: number;
  speaking?: number;
  mode: 'practice' | 'exam' | 'mock' | string;
  score?: number;
  skill?: string;
  title?: string;
  date?: string;
}

export interface AIDiagnosticFeedback {
  listening: string;
  reading: string;
  writing: string;
  speaking: string;
}

export interface QuestionHighlightItem {
  title: string;
  type_name: string;
  total_attempts: number;
  accuracy_rate: number;
  metric_type?: "accuracy" | "band";
  avg_band?: number;
  note?: string;
  delta_badge?: string;
}

export interface QuestionTypeHighlights {
  most_practiced: QuestionHighlightItem;
  most_stable: QuestionHighlightItem;
  most_improved: QuestionHighlightItem;
  needs_improvement: QuestionHighlightItem;
}

export interface QuestionTypeReportRow {
  type_name: string;
  skill: string;
  total_questions: number;
  correct: number;
  incorrect: number;
  accuracy: number;
  metric_type?: "accuracy" | "band";
  avg_band?: number;
  last_practiced: string;
}

export interface PracticeHistoryItem {
  id: string;
  test_id?: string;
  mode?: string;
  status?: string;
  testName: string;
  type_badge: string;
  band: number;
  score_percent: number;
  skill: string;
  submittedAt: string;
}

export interface LearningProfileTestPracticeData {
  skill_averages: Record<string, WeeklySkillStat>;
  score_tracking: TestScoreTracking[];
  ai_feedback: AIDiagnosticFeedback;
  highlights: QuestionTypeHighlights;
  question_type_report: QuestionTypeReportRow[];
  recent_history: PracticeHistoryItem[];
  criterion_mastery?: {
    writing: CriterionMasteryItem[];
    speaking: CriterionMasteryItem[];
  };
  monthly_progression?: MonthlyProgressionPoint[];
  monthly_scorecard?: MonthlyScorecard;
}

export interface GoalUpdatePayload {
  target_overall?: number;
  target_listening?: number;
  target_reading?: number;
  target_writing?: number;
  target_speaking?: number;
  test_date?: string;
}

export interface PlacementConfig {
  enabled: boolean;
  retake_cooldown_days: number;
  listening_questions_target: number;
  reading_questions_target: number;
  min_answered_ratio: number;
  duration_minutes: number;
  auto_lock_first_valid_attempt: boolean;
}

export interface OptionalPlacementLink {
  id: string;
  title: string;
  skill: "writing" | "speaking" | string;
  duration_minutes: number;
  is_placement: boolean;
  url: string;
}

export interface PlacementQuestionOption {
  key?: string;
  text?: string;
  diagram_coordinate?: string;
}

export interface PlacementQuestion {
  id: string;
  number: number;
  prompt: string | null;
  options?: PlacementQuestionOption[] | null;
  max_words?: number | null;
}

export interface PlacementQuestionGroup {
  id: string;
  order_no: number;
  question_type: string;
  instructions?: string | null;
  image_key?: string | null;
  content?: {
    ui_question_type?: string | null;
    template?: string | null;
    options_pool?: PlacementQuestionOption[] | null;
    diagram_image_url?: string | null;
    select_count?: number | null;
    allow_reuse?: boolean | null;
    max_words?: number | null;
  };
  questions: PlacementQuestion[];
}

export interface PlacementSectionPayload {
  id: string;
  order_no: number;
  title?: string | null;
  test_id: string;
  test_title: string;
  skill: "listening" | "reading";
  passage_text?: string | null;
  audio_key?: string | null;
  question_groups: PlacementQuestionGroup[];
}

export interface PlacementSessionStart {
  session_id: string;
  duration_minutes: number;
  min_answered_ratio: number;
  listening_section: PlacementSectionPayload;
  reading_section: PlacementSectionPayload;
}

export interface PlacementWeakQType {
  question_type: string;
  correct: number;
  total: number;
  accuracy: number;
}

export interface PlacementSkillBreakdown {
  raw: number;
  total: number;
  scaled_40: number;
  base_band: number;
  avg_b: number;
  irt_delta: number;
  calibrated_questions: number;
  band: number;
}

export interface PlacementSubmitResult {
  session_id: string;
  status: string;
  listening_band: number;
  reading_band: number;
  overall_band: number;
  listening_raw: number;
  listening_total: number;
  reading_raw: number;
  reading_total: number;
  irt_theta: number | null;
  breakdown?: {
    time_spent_sec?: number | null;
    listening?: PlacementSkillBreakdown;
    reading?: PlacementSkillBreakdown;
    question_type_breakdown?: PlacementWeakQType[];
  };
  completed_at?: string | null;
  optional_writing_test?: OptionalPlacementLink | null;
  optional_speaking_test?: OptionalPlacementLink | null;
}

export interface PlacementStatusData {
  enabled: boolean;
  config: PlacementConfig;
  baseline: {
    input_band: number | null;
    baseline_source: BaselineSource;
    baseline_verified_at?: string | null;
    listening?: number | null;
    reading?: number | null;
    writing?: number | null;
    speaking?: number | null;
  };
  can_retake: boolean;
  next_retake_at?: string | null;
  latest_session?: PlacementSubmitResult | null;
  optional_writing_test?: OptionalPlacementLink | null;
  optional_speaking_test?: OptionalPlacementLink | null;
}
