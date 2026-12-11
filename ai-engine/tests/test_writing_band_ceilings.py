"""Writing code-owned ceilings (spec 009 BR-26/27): pure measurement and in-place application."""
import pytest

from schemas.llm_output import AgentCriterionOutput, AllAgentOutputs
from services.writing.writing_band_ceilings import (
    apply_writing_ceilings, ends_mid_sentence, measure_writing_ceilings,
)

FINISHED = "A finished essay."


def limits(ceilings) -> dict[str, float]:
    """Strictest ceiling per criterion; criteria without one are absent."""
    out: dict[str, float] = {}
    for item in ceilings.items:
        out[item.criterion] = min(out.get(item.criterion, 9.0), item.max_band)
    return out


def length_only(task, words):
    return limits(measure_writing_ceilings(task, words, 3, FINISHED))


def outputs(ta=8.0, cc=8.0, lr=8.0, gra=8.0, flags=None):
    make = lambda band: AgentCriterionOutput(band=band, summary="LLM summary.")
    return AllAgentOutputs(ta=make(ta), cc=make(cc), lr=make(lr), gra=make(gra), task_flags=flags)


ALL_ONE = {"ta": 1.0, "cc": 1.0, "lr": 1.0, "gra": 1.0}
ALL_TWO = {"ta": 2.0, "cc": 2.0, "lr": 2.0, "gra": 2.0}
TIER1 = {"ta": 3.0, "cc": 3.5, "lr": 3.5, "gra": 3.5}
TIER2 = {"ta": 4.0, "cc": 5.0, "lr": 5.0, "gra": 5.0}
TIER3 = {"ta": 5.0, "cc": 5.5, "lr": 5.5, "gra": 5.5}
TIER4 = {"ta": 5.5}


@pytest.mark.parametrize("task, words, expected", [
    ("task2", 0, ALL_ONE), ("task2", 20, ALL_ONE), ("task2", 21, ALL_TWO), ("task2", 49, ALL_TWO),
    ("task2", 50, TIER1), ("task2", 74, TIER1),
    ("task2", 75, TIER2), ("task2", 149, TIER2), ("task2", 150, TIER3), ("task2", 199, TIER3),
    ("task2", 200, TIER4), ("task2", 249, TIER4), ("task2", 250, {}), ("task2", 400, {}),
    ("task1", 20, ALL_ONE), ("task1", 21, ALL_TWO), ("task1", 29, ALL_TWO),
    ("task1", 30, TIER1), ("task1", 44, TIER1), ("task1", 45, TIER2),
    ("task1", 89, TIER2), ("task1", 90, TIER3), ("task1", 119, TIER3), ("task1", 120, TIER4),
    ("task1", 149, TIER4), ("task1", 150, {}),
])
def test_word_count_tiers_at_every_boundary(task, words, expected):
    """Exactly 0.2 / 0.3 / 0.6 / 0.8 / 1.0 of the minimum falls into the next, looser tier."""
    assert length_only(task, words) == expected


@pytest.mark.parametrize("text, unfinished", [
    ("It ends here.", False), ("Is it?", False), ("Yes!", False), ("It ends here.  \n", False),
    ('He said "stop."', False), ("He said “stop.”", False), ("(as shown.)", False),
    ("It stops in the middle of", True), ('He said "stop', True), ("A list:", True), ("Ends with a comma,", True),
])
def test_mid_sentence_detection(text, unfinished):
    assert ends_mid_sentence(text) is unfinished


def test_unfinished_sentence_caps_ta_and_cc_only_above_twenty_words():
    cut = "and then the writer stopped writing in the middle of"
    measured = measure_writing_ceilings("task2", 300, 4, cut)
    assert limits(measured) == {"ta": 5.0, "cc": 5.0}
    assert {(i.criterion, i.rule) for i in measured.items} == {("ta", "unfinished_sentence"), ("cc", "unfinished_sentence")}
    assert measured.items[1].note == "Bài chưa viết xong (dừng giữa câu) nên thiếu mạch hoàn chỉnh, CC tối đa 5.0."
    rules = {i.rule for i in measure_writing_ceilings("task2", 20, 1, cut).items}
    assert rules == {"too_short"}


@pytest.mark.parametrize("paragraphs, words, capped", [
    (1, 300, True), (1, 100, True), (1, 99, False), (2, 300, False), (0, 300, False),
])
def test_single_paragraph_caps_cc_from_100_words(paragraphs, words, capped):
    items = measure_writing_ceilings("task2", words, paragraphs, FINISHED).items
    rule = [(i.criterion, i.max_band) for i in items if i.rule == "single_paragraph"]
    assert rule == ([("cc", 5.0)] if capped else [])


@pytest.mark.parametrize("task, flags, expected", [
    ("task2", {"off_topic": "fully"}, {"ta": 2.0, "cc": 3.0, "lr": 3.0, "gra": 3.0}),
    ("task2", {"off_topic": " Fully "}, {"ta": 2.0, "cc": 3.0, "lr": 3.0, "gra": 3.0}),
    ("task2", {"off_topic": "partly"}, {"ta": 5.0}),
    ("task2", {"off_topic": "no", "has_conclusion": True}, {}),
    ("task2", {"has_conclusion": False}, {"ta": 5.0, "cc": 5.0}),   # unfinished essay: no complete progression
    ("task2", {"has_overview": False}, {}),                 # overview is a Task 1 flag
    ("task1", {"has_overview": False}, {"ta": 5.0}),
    ("task1", {"has_conclusion": False}, {}),               # conclusion is a Task 2 flag
    ("task1", {"off_topic": "fully", "has_overview": False}, {"ta": 2.0, "cc": 3.0, "lr": 3.0, "gra": 3.0}),
    ("task2", {"has_conclusion": "false"}, {}),             # only an explicit boolean False counts
    ("task2", {"has_conclusion": 0}, {}),
    ("task2", {"has_conclusion": None}, {}),
    ("task2", {"off_topic": True}, {}),
    ("task2", {"off_topic": "maybe"}, {}),
    ("task2", None, {}), ("task2", "fully", {}), ("task2", ["fully"], {}), ("task2", {}, {}),
])
def test_llm_flags_and_garbage(task, flags, expected):
    assert limits(measure_writing_ceilings(task, 300, 4, FINISHED, flags)) == expected


def test_lowest_ceiling_wins_and_overall_recomputes():
    ceilings = measure_writing_ceilings("task2", 180, 1, "cut off in the", {"off_topic": "fully"})
    graded = outputs(8.0, 8.0, 8.0, 8.0)
    apply_writing_ceilings(graded, ceilings)
    # TA: tier3 5.0, unfinished 5.0, off-topic 2.0 → 2.0; CC: tier3 5.5, unfinished/one paragraph 5.0, off-topic 3.0
    assert (graded.ta.band, graded.cc.band, graded.lr.band, graded.gra.band) == (2.0, 3.0, 3.0, 3.0)
    assert graded.overall_band == 3.0
    assert graded.ta.summary.startswith("Bài lạc đề hoàn toàn nên TA tối đa 2.0.")


def test_summary_prefixed_only_when_the_band_dropped():
    graded = outputs(ta=5.0, cc=7.0)
    applied = apply_writing_ceilings(graded, measure_writing_ceilings("task2", 180, 3, FINISHED))
    assert graded.ta.band == 5.0 and graded.ta.summary == "LLM summary."      # already at the ceiling
    assert graded.cc.band == 5.5 and graded.cc.summary == "Bài có 180/250 từ nên CC, LR, GRA tối đa 5.5. LLM summary."
    lowered = {item["criterion"]: item["lowered"] for item in applied.as_dict()}
    assert lowered == {"ta": False, "cc": True, "lr": True, "gra": True}


def test_band_below_every_ceiling_is_untouched():
    graded = outputs(4.0, 4.0, 4.0, 4.0)
    applied = apply_writing_ceilings(graded, measure_writing_ceilings("task2", 180, 3, FINISHED))
    assert graded.overall_band == 4.0 and not any(item.lowered for item in applied.items)


def test_shared_criterion_object_is_not_capped_through_aliasing():
    shared = AgentCriterionOutput(band=8.0, summary="s")
    graded = AllAgentOutputs(ta=shared, cc=shared, lr=shared, gra=shared)
    apply_writing_ceilings(graded, measure_writing_ceilings("task1", 130, 3, FINISHED))   # TA only, 5.5
    assert (graded.ta.band, graded.cc.band) == (5.5, 8.0) and shared.band == 8.0


def test_as_dict_shape_lists_every_rule_with_a_vietnamese_note():
    applied = apply_writing_ceilings(outputs(), measure_writing_ceilings("task2", 110, 1, FINISHED,
                                                                        {"has_conclusion": False}))
    rows = applied.as_dict()
    assert all(set(row) == {"criterion", "max_band", "rule", "note", "lowered"} for row in rows)
    assert {(r["criterion"], r["rule"]) for r in rows} == {
        ("ta", "word_count"), ("cc", "word_count"), ("lr", "word_count"), ("gra", "word_count"),
        ("cc", "single_paragraph"), ("ta", "no_conclusion"), ("cc", "no_conclusion")}
    assert rows[0]["note"] == "Bài có 110/250 từ nên TA tối đa 4.0."


def test_no_conclusion_cc_ceiling_loses_to_a_stricter_word_tier():
    """Lowest wins: 60/250 words caps CC at 3.5, below the 5.0 of the missing conclusion."""
    graded = outputs()
    applied = apply_writing_ceilings(graded, measure_writing_ceilings("task2", 60, 2, FINISHED, {"has_conclusion": False}))
    assert graded.cc.band == 3.5 and graded.cc.summary.startswith("Bài có 60/250 từ")
    assert [i.lowered for i in applied.items if i.criterion == "cc"] == [True, True]


def test_no_ceiling_for_a_complete_essay():
    assert measure_writing_ceilings("task2", 280, 4, FINISHED, {"off_topic": "no", "has_conclusion": True}).as_dict() == []


# ── Paragraphs separated by a single Enter still count as paragraphs ──────────
def _processed(essay: str):
    from schemas.input import EssayInput
    from utils.preprocessor import preprocess
    return preprocess(EssayInput(title="Some prompt", essay=essay))


def test_single_newline_paragraphs_are_counted():
    from services.writing.writing_band_ceilings import visible_paragraph_count
    body = ("Word " * 40).strip() + "."
    essay = "\n".join([body, body, body])          # one Enter between paragraphs, no blank line
    processed = _processed(essay)
    assert len(processed.paragraphs) == 1             # the preprocessor sees one block
    assert visible_paragraph_count(processed) == 3    # the learner sees three paragraphs


def test_one_block_without_line_breaks_stays_one_paragraph():
    from services.writing.writing_band_ceilings import visible_paragraph_count
    processed = _processed(("Word " * 120).strip() + ".")
    assert visible_paragraph_count(processed) == 1
