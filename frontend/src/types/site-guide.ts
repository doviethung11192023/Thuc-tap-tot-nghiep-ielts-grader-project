export type GuideRole = "student" | "expert" | "admin";

export type GuideTab = "quests" | "xray" | "ask";

export interface GuideTargetSpec {
  id: string;
  selector: string;
  route: string;
  tab?: string;
  allowedRoles: GuideRole[];
  fallbackCardId?: string;
  label: string;
}

export interface GuideTourStep {
  id: string;
  targetId: string;
  title: string;
  body: string;
  ctaLabel?: string;
  placement?: "top" | "bottom" | "left" | "right" | "auto";
}

export interface GuideTourDef {
  id: string;
  title: string;
  summary: string;
  estimatedTime: string;
  role: GuideRole;
  steps: GuideTourStep[];
}

export interface GuideConceptCard {
  id: string;
  title: string;
  badge?: string;
  category: string;
  summary: string;
  sopSteps: string[];
  formula?: string;
  targetId?: string;
  relatedRoute?: string;
  tourId?: string;
}

export type GuideActionType = "nav" | "spotlight" | "tour";

export interface GuideActionCommand {
  type: GuideActionType;
  id: string;
  label: string;
}

export interface GuidePreferences {
  completed_tours: string[];
  dismissed_nudges: string[];
  xray_default: boolean;
  last_tab: GuideTab;
}

export interface GuideChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  actions: GuideActionCommand[];
  feedback?: "up" | "down";
  error?: boolean;
}

export interface GuideMilestoneDef {
  id: string;
  stepNumber: number;
  title: string;
  description: string;
  targetId?: string;
  tourId?: string;
  route: string;
  ctaLabel: string;
}

export interface GuideMilestoneProgress extends GuideMilestoneDef {
  completed: boolean;
  current: boolean;
}

export interface GuideRolePack {
  role: GuideRole;
  title: string;
  subtitle: string;
  cards: GuideConceptCard[];
  tours: GuideTourDef[];
  milestones: GuideMilestoneDef[];
  quickPrompts: string[];
}
