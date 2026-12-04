import re
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import date, datetime

def validate_band_score(v: Optional[float]) -> Optional[float]:
    if v is not None:
        if not (0.0 <= v <= 9.0):
            raise ValueError("Band score must be between 0.0 and 9.0")
        if (round(v * 2, 2)) % 1 != 0:
            raise ValueError("Band score must be an increment of 0.5 (e.g. 6.0, 6.5, 7.0)")
    return v

class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    avatar_url: Optional[str] = None
    voice_consent: Optional[bool] = None

class UserProfileResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str = "learner"
    is_active: bool = True
    is_activated: bool = True
    voice_consent_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

class LearnerGoalUpdate(BaseModel):
    input_band: Optional[float] = Field(None, ge=0.0, le=9.0)
    target_overall: Optional[float] = Field(None, ge=0.0, le=9.0)
    target_listening: Optional[float] = Field(None, ge=0.0, le=9.0)
    target_reading: Optional[float] = Field(None, ge=0.0, le=9.0)
    target_writing: Optional[float] = Field(None, ge=0.0, le=9.0)
    target_speaking: Optional[float] = Field(None, ge=0.0, le=9.0)
    test_date: Optional[date] = None

    _check_input = validator("input_band", allow_reuse=True)(validate_band_score)
    _check_overall = validator("target_overall", allow_reuse=True)(validate_band_score)
    _check_listening = validator("target_listening", allow_reuse=True)(validate_band_score)
    _check_reading = validator("target_reading", allow_reuse=True)(validate_band_score)
    _check_writing = validator("target_writing", allow_reuse=True)(validate_band_score)
    _check_speaking = validator("target_speaking", allow_reuse=True)(validate_band_score)

    @validator("test_date")
    def validate_test_date(cls, v):
        if v is not None and v < date.today():
            raise ValueError("Target test date must be today or in the future")
        return v

class LearnerGoalResponse(BaseModel):
    user_id: str
    input_band: Optional[float] = None
    baseline_source: Optional[str] = None
    baseline_listening: Optional[float] = None
    baseline_reading: Optional[float] = None
    baseline_writing: Optional[float] = None
    baseline_speaking: Optional[float] = None
    baseline_verified_at: Optional[datetime] = None
    target_overall: Optional[float] = None
    target_listening: Optional[float] = None
    target_reading: Optional[float] = None
    target_writing: Optional[float] = None
    target_speaking: Optional[float] = None
    test_date: Optional[date] = None
    updated_at: Optional[datetime] = None

class UserProgressResponse(BaseModel):
    total_essays: int
    avg_overall_band: float
    avg_tr_score: float
    avg_cc_score: float
    avg_lr_score: float
    avg_gra_score: float
    best_overall_band: float
    last_submission_at: Optional[datetime] = None


_GUIDE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,80}$")
_VALID_GUIDE_TABS = {"quests", "xray", "ask"}


class GuidePreferencesResponse(BaseModel):
    completed_tours: List[str] = Field(default_factory=list)
    dismissed_nudges: List[str] = Field(default_factory=list)
    xray_default: bool = False
    last_tab: str = "quests"


class GuidePreferencesUpdate(BaseModel):
    completed_tours: Optional[List[str]] = None
    dismissed_nudges: Optional[List[str]] = None
    xray_default: Optional[bool] = None
    last_tab: Optional[str] = None

    @validator("completed_tours", "dismissed_nudges")
    def validate_id_list(cls, v):
        if v is None:
            return v
        if len(v) > 50:
            raise ValueError("Maximum 50 entries allowed")
        cleaned: List[str] = []
        seen = set()
        for item in v:
            s = str(item or "").strip()
            if not _GUIDE_ID_RE.match(s):
                raise ValueError(f"Invalid guide identifier: {s[:30]}")
            if s not in seen:
                seen.add(s)
                cleaned.append(s)
        return cleaned

    @validator("last_tab")
    def validate_last_tab(cls, v):
        if v is not None and v not in _VALID_GUIDE_TABS:
            raise ValueError("last_tab must be one of quests, xray, ask")
        return v
