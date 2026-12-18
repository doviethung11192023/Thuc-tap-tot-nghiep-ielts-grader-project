export type WindowDays = 7 | 30 | 90;
export type FunnelEngineFilter = "all" | "next_step" | "roadmap";
export type ExperimentMode = "none" | "aa" | "mrt" | "rct";

export interface TrackingFlags {
  recommendation_tracking: { logging_enabled: boolean };
  experiment_config: {
    active: ExperimentMode;
    effective_active: ExperimentMode;
    experiment_key: string | null;
    aa_key: string;
    mrt_key: string;
    rct_key: string;
    p_treatment: number;
    starts_at: string | null;
    ends_at: string | null;
    consent_version: string;
  };
}

export interface Tier1ModelMetric {
  auc: number;
  log_loss: number;
  brier: number;
  ece: number;
  auc_ci95: [number, number];
}

export interface Tier2CompositeStat {
  mean: number;
  sd: number;
  median: number;
}

export interface Tier2PairwiseStat {
  m1: string;
  m2: string;
  label: string;
  mean_diff: number;
  ci_low: number;
  ci_high: number;
  p: number;
  p_holm: number;
  r: number;
}

export interface Tier2BestChoiceStat {
  count: number;
  n: number;
  rate: number;
  ci_low: number;
  ci_high: number;
  p: number;
}

export interface EvaluationSnapshot {
  generated_at: string;
  source_commit: string;
  source_sha256: Record<string, string>;
  tier1: {
    label: string;
    split_key: string;
    dataset: { answers: number; learners: number; attempts: number; blank_share: number };
    real_split: { n_train: number; n_test: number; test_learners: number; test_attempts: number; models: Record<string, Tier1ModelMetric> };
    simulated: { n_train: number; n_test: number; test_learners: number; models: Record<string, Tier1ModelMetric> };
  };
  tier2: {
    limitation: string;
    stability_label: string;
    composite: { engine_a: Tier2CompositeStat; engine_b: Tier2CompositeStat; b1: Tier2CompositeStat };
    friedman: { chi2: number; p: number; kendall_w: number };
    pairwise: Tier2PairwiseStat[];
    best_choice: { engine_a: Tier2BestChoiceStat; engine_b: Tier2BestChoiceStat; b1: Tier2BestChoiceStat };
    criteria: Record<string, { engine_a: number; engine_b: number; b1: number }>;
    stability: {
      n_scenarios: number;
      n_composites: number;
      n_items: number;
      composite_icc: { icc: number; ci_low: number; ci_high: number; interpretation: string };
      item_icc: { icc: number; ci_low: number; ci_high: number; interpretation: string };
      exact_match_pct: number;
      within_1_pct: number;
      best_same_count: number;
    };
  };
  tier34_pipeline_check: {
    label: string;
    statsmodels_version: string;
    seed: number;
    checks: Record<string, Record<string, unknown> & { pass: boolean }>;
  };
}

export interface RecEvalOverviewData {
  window_days: number;
  truncated: boolean;
  excluded_count: number;
  flags: TrackingFlags;
  counts: { impressions: number; learners: number };
  snapshot: EvaluationSnapshot | null;
  data_note: string | null;
}

export interface RateMetric {
  count: number;
  total: number;
  rate: number;
}

export interface FunnelSubset {
  impressions: number;
  learners: number;
  start_and_keep_24h: RateMetric;
  valid_completion: RateMetric;
  follow_7d: RateMetric;
  retention_7d: RateMetric;
  rank_distribution: { "1": number; "2": number; "3": number; other: number };
  daily_series: Array<{ date: string; impressions: number; started_24h: number }>;
}

export interface RecEvalFunnelData {
  window_days: number;
  engine: FunnelEngineFilter;
  truncated: boolean;
  excluded_count: number;
  logging_enabled: boolean;
  overall: FunnelSubset;
  by_engine: { next_step: FunnelSubset; roadmap: FunnelSubset };
  data_note: string | null;
}

export interface SrmResult {
  n_treatment: number;
  n_control: number;
  total: number;
  expected_p: number;
  chi2: number;
  p: number;
  alert: boolean;
  warning: string | null;
}

export interface RecEvalExperimentsData {
  window_days: number;
  truncated: boolean;
  excluded_count: number;
  flags: TrackingFlags;
  consents: { active: number; withdrawn: number; total: number };
  impressions_by_experiment: Array<{ experiment_key: string; treatment: number; control: number; total: number; srm: SrmResult }>;
  assignments_by_experiment: Array<{ experiment_key: string; treatment: number; control: number; withdrawn: number; total: number }>;
  data_note: string | null;
}

export interface RecEvalPersonalizationData {
  window_days: number;
  truncated: boolean;
  excluded_count: number;
  logging_enabled: boolean;
  priority_skill_by_engine: { next_step: Record<string, number>; roadmap: Record<string, number> };
  top_weak_spots: Array<{ label: string; count: number }>;
  diversity: { unique_lists: number; unique_learners: number; lists_per_learner: number; unique_tests_recommended: number };
  goal_history: { changes_count: number; learners_changed_count: number; current_target_distribution: Array<{ band: string; count: number }> };
  engine_a_avg_predicted_correct: number | null;
  data_note: string | null;
}
