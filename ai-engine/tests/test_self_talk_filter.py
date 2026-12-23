"""Phần model tự tranh luận không được tới tay Learner, ở cả 4 tiêu chí (sự cố thẻ GRA ngày 2026-12-23)."""
import pytest

from schemas.llm_output import AgentCriterionOutput, AllAgentOutputs
from services.writing.synthesis_service import _CRITERIA, _criterion_block, drop_debated_points
from utils.annotation_normalizer import apply_corrections, locate_and_dedupe
from utils.self_talk_filter import has_self_talk, strip_self_talk

ESSAY = "Building many schools and paying many teachers cost a lot of money. However, students is happy."
LEAKED = (
    "The subject 'Building many schools and paying many teachers' is treated as a singular activity here. "
    "Actually, 'Building... and paying...' is a compound subject, so 'cost' is technically correct. "
    "Let's look closer. 'Building X and paying Y' -> Plural. Wait, the feedback said: 'should be costs'. "
    "Let's pick a clearer error from the feedback."
)
CITES_FEEDBACK = "As per the examiner feedback, this compound gerund subject was marked as requiring a singular verb."


def _anno(category, explanation, **extra):
    return {"type": "error", "category": category, "title": "Agreement", "explanation": explanation,
            "original_text": "teachers cost", "corrected_text": "teachers costs", **extra}


@pytest.mark.parametrize("category", ["TR", "TA", "CC", "LR", "GRA"])
@pytest.mark.parametrize("explanation", [LEAKED, CITES_FEEDBACK])
def test_leaked_annotation_and_its_correction_are_dropped(category, explanation):
    good = {"type": "error", "category": "GRA", "title": "Agreement", "original_text": "students is",
            "corrected_text": "students are", "explanation": "'Students' is plural, so use 'are'."}
    kept = locate_and_dedupe([_anno(category, explanation), good], ESSAY)
    assert [a["original_text"] for a in kept] == ["students is"]
    revised = apply_corrections(ESSAY, kept)
    assert "teachers cost a lot" in revised and "students are happy" in revised


def test_leak_does_not_enter_through_the_overlap_merge():
    clean = _anno("GRA", "Use a singular verb here.")
    kept = locate_and_dedupe([clean, _anno("LR", LEAKED, original_text="paying many teachers cost")], ESSAY)
    assert [a["explanation"] for a in kept] == ["Use a singular verb here."]


DEBATED = {"issue": "Subject-verb agreement errors",
           "evidence": "Building... cost a lot. (Actually, 'Building... and paying...' is plural. Let's find actual errors.)"}
CLEAR = {"issue": "Article errors", "evidence": "go to university in the time"}


def _outputs(**changed):
    base = {attr: AgentCriterionOutput(band=6.0, summary="Fine.", issues=[CLEAR]) for attr in _CRITERIA.values()}
    return AllAgentOutputs(**{**base, **changed})


@pytest.mark.parametrize("attr", list(_CRITERIA.values()))
def test_debated_grading_points_never_reach_the_rewrite_step(attr):
    agent = AgentCriterionOutput(band=5.5, summary="Limited. Wait, it is fine.", strengths=["Hmm, let me check"],
                                 issues=[DEBATED, CLEAR], improvements=[DEBATED])
    result = drop_debated_points(_outputs(**{attr: agent}), ESSAY)
    cleaned = getattr(result, attr)
    assert (cleaned.band, cleaned.summary) == (5.5, "Limited.")
    assert (cleaned.strengths, cleaned.issues, cleaned.improvements) == ([], [CLEAR], [])
    assert agent.issues == [DEBATED, CLEAR]      # the graded original is not modified


def test_evidence_quoting_the_essay_is_not_mistaken_for_self_talk():
    essay = "Actually, students is happy."
    point = {"issue": "Agreement", "evidence": essay}
    agent = AgentCriterionOutput(band=6.0, summary="", issues=[point])
    assert drop_debated_points(_outputs(gra=agent), essay).gra.issues == [point]


@pytest.mark.parametrize("key", list(_CRITERIA))
def test_sub_criteria_keep_only_the_part_before_the_self_talk(key):
    node = {key: {"sub_criteria": {"a": "Good range. Actually, the range is limited.", "b": "Let's re-read it."}}}
    block = _criterion_block(node, key, AgentCriterionOutput(band=6.0, summary=""))
    assert block["sub_criteria"] == {"a": "Good range."}


@pytest.mark.parametrize("text", [
    "The learner overuses 'Actually, I think' at the start of sentences.",
    "\"Let's look at\" is too informal for an essay.",
    "Use 'wait' instead of 'waits' after a plural subject.",
    "The sentence actually needs a main verb.",
    "The essay does not address the prompt. Examiners expect a clear position.",
    "Let the reader see the link between the ideas.",
])
def test_normal_feedback_is_untouched(text):
    assert not has_self_talk(text)
    assert strip_self_talk(text) == text
    assert locate_and_dedupe([_anno("LR", text)], ESSAY)


def test_correction_is_checked_but_the_learners_own_wording_is_allowed():
    essay = "Actually, students is happy. They learns fast."
    own = _anno("GRA", "Plural subject.", original_text="Actually, students is", corrected_text="Actually, students are")
    leaked = _anno("GRA", "Plural subject.", original_text="They learns", corrected_text="They learn. Wait, no change needed.")
    assert [a["corrected_text"] for a in locate_and_dedupe([own, leaked], essay)] == ["Actually, students are"]
