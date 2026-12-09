"""Pipeline routing: Task 1 uses vision + Task 1 knowledge + ceilings; Task 2 always the reference flow."""
from types import SimpleNamespace

import pytest

import services.writing.grading_pipeline as gp
from schemas.llm_output import AgentCriterionOutput, AllAgentOutputs
from services.writing.chart_describer import ChartDescription
from services.writing.reference_corpus import ReferenceCorpusError
from services.langfuse.prompt_manager import CompiledPrompt, resolve_agent_prompt_name
from services.llm.prompt_builder import CriterionPrompts

ESSAY = ("The bar chart compares aid from six countries between 2008 and 2010. Overall, the USA gave the most. "
         "Britain came second, while Japan and Germany gave similar amounts throughout the period. "
         "France gave slightly less than Germany, and Sweden gave the least of all six donors. "
         "Every country except Japan increased its aid over the three years shown.")   # 58 words: above 20% of both minimums, so graded by the LLM


@pytest.mark.parametrize("raw, expected", [
    (None, "task2"), ("", "task2"), ("task2", "task2"), ("task1", "task1"),
    ("Task 1", "task1"), ("writing_task1", "task1"), ("1", "task1"), ("other", "task2"),
])
def test_normalize_task(raw, expected):
    assert gp.normalize_task(raw) == expected


def test_prompt_name_resolution():
    assert resolve_agent_prompt_name("ta", "task1") == "writing/task1/ta"
    assert resolve_agent_prompt_name("cc", "task1") == "writing/common/cc"
    assert resolve_agent_prompt_name("cc", "task2") == "writing/common/cc"
    with pytest.raises(ValueError, match="writing/task2/grade"):
        resolve_agent_prompt_name("ta", "task2")      # Task 2 has no TA agent any more


@pytest.fixture
def stubbed(monkeypatch):
    seen = {}
    out = AgentCriterionOutput(band=6.0, summary="s")

    monkeypatch.setattr(gp, "compute_lexical", lambda processed: object())
    monkeypatch.setattr(gp, "get_prompt_manager", lambda: object())

    async def fake_describe(title, image_url, pm):
        seen["image_url"] = image_url
        return ChartDescription(available=True, chart_type="bar_chart", overview="USA highest")

    def fake_build(**kwargs):
        seen["build"] = kwargs
        ta = CompiledPrompt([], "plus", 0.0, 100, SimpleNamespace(version=3))
        other = CompiledPrompt([], "flash", 0.0, 100, SimpleNamespace(version=1))
        return CriterionPrompts(ta, other, other, other)

    async def fake_eval(prompts):
        return AllAgentOutputs(ta=out, cc=out, lr=out, gra=out, task_flags=seen.get("flags"))

    class FakeSynthesis:
        def __init__(self, prompt_manager=None):
            pass

        async def synthesize_and_rewrite(self, **kwargs):
            seen["synthesis_task"] = kwargs["task"]
            seen["synthesis_visual"] = kwargs.get("visual_description")
            seen["synthesis_outputs"] = kwargs["all_agent_outputs"]
            return {"task_type": kwargs["task"], "scores": {"overall_band": 6.0}, "inline_annotations": []}

    monkeypatch.setattr(gp, "describe_chart", fake_describe)
    monkeypatch.setattr(gp, "build_criterion_prompts", fake_build)
    monkeypatch.setattr(gp, "evaluate_all_criteria", fake_eval)
    monkeypatch.setattr(gp, "SynthesisService", FakeSynthesis)
    return seen


@pytest.mark.asyncio
async def test_task1_routing(stubbed):
    result = await gp.run_grading_pipeline("The chart shows aid.", ESSAY, "task1", "https://r2/x.png")
    assert stubbed["image_url"] == "https://r2/x.png"
    assert "classifier_called" not in stubbed
    assert stubbed["build"]["task"] == "task1"
    assert stubbed["build"]["task_type"].task_type == "bar_chart"
    assert "USA highest" in stubbed["build"]["visual_description"]
    assert stubbed["synthesis_task"] == "task1"
    assert "USA highest" in stubbed["synthesis_visual"]
    assert result["visual_analysis"]["chart_type"] == "bar_chart"
    assert result["task_subtype"] == "bar_chart"
    assert result["model"] == "ta=plus; cc,lr,gra=flash"
    assert result["prompt_versions"] == {"ta": 3, "cc": 1, "lr": 1, "gra": 1}


@pytest.mark.asyncio
async def test_task2_always_runs_the_reference_flow(stubbed, monkeypatch):
    async def fake_reference(title, essay, guard=None):
        return {"pipeline": "reference"}

    monkeypatch.setattr(gp, "run_task2_reference_pipeline", fake_reference)
    result = await gp.run_grading_pipeline("Discuss both views.", ESSAY, "task2")
    assert result == {"pipeline": "reference"} and "build" not in stubbed


@pytest.mark.asyncio
async def test_missing_reference_corpus_propagates_without_fallback(stubbed, monkeypatch):
    async def no_corpus(title, essay, guard=None):
        raise ReferenceCorpusError("corpus missing")

    monkeypatch.setattr(gp, "run_task2_reference_pipeline", no_corpus)
    with pytest.raises(ReferenceCorpusError):
        await gp.run_grading_pipeline("Discuss both views.", ESSAY, "task2")
    assert "build" not in stubbed                      # no criterion agents as a fallback


LONG_REPORT = (
    "Donor nations provided development grants across Africa and Asia between two thousand ten and twenty. "
    "Education budgets expanded steadily after rural schools received solar panels, clean water pipes, and trained teachers. "
    "Healthcare clinics treated millions of children against seasonal malaria while vaccine cold chains reached mountain villages. "
    "Agricultural cooperatives introduced drought resistant seeds so smallholder farmers could double harvests despite erratic rainfall patterns. "
    "Clean transport corridors connected coastal ports with inland markets, cutting freight transit delays by forty percent. "
    "Solar microgrids powered evening workshops where local mechanics repaired irrigation pumps and cold storage equipment reliably. "
    "Community libraries supplied digital textbooks alongside vocational courses for young women entering modern technical careers. "
    "Coastal fisheries adopted sustainable quotas under municipal monitoring to rebuild marine stocks near southern harbors. "
    "Municipal audit boards published transparent annual accounts detailing every infrastructure expenditure completed across provinces."
)     # 140 words, one paragraph, ends with "."


@pytest.mark.asyncio
async def test_task1_ceilings_apply_before_synthesis(stubbed):
    """BR-26/27: 140/150 words caps TA at 5.5; one paragraph caps CC; no overview flag caps TA at 5.0."""
    stubbed["flags"] = {"off_topic": "no", "has_overview": False}
    result = await gp.run_grading_pipeline("The chart shows aid.", LONG_REPORT, "task1", "https://r2/x.png")
    seen = stubbed["synthesis_outputs"]
    assert (seen.ta.band, seen.cc.band, seen.lr.band, seen.gra.band) == (5.0, 5.0, 6.0, 6.0)
    assert seen.ta.summary.startswith("Bài không có câu tổng quan")
    rules = {(c["criterion"], c["rule"]) for c in result["ceilings"]}
    assert rules == {("ta", "word_count"), ("cc", "single_paragraph"), ("ta", "no_overview")}


@pytest.mark.asyncio
async def test_task1_with_approved_key_skips_image_and_adds_checklist(stubbed, monkeypatch):
    """Spec 006: an approved key replaces the vision pass; the checklist feeds the rewrite."""
    from services.writing.key_point_checker import judge
    from tests.test_answer_key_and_key_points import SPREADS
    from schemas.answer_key import parse_answer_key

    async def fake_check(essay, key, pm):
        return judge(key, {"items": [{"id": "f2", "covered": True,
                                      "stated": [{"series": "Butter", "label": "1986", "value": 220}]}]})

    monkeypatch.setattr(gp, "run_key_point_check", fake_check)
    result = await gp.run_grading_pipeline("The graph shows spreads.", ESSAY, "task1", "https://r2/x.png",
                                           answer_key=SPREADS)
    assert "image_url" not in stubbed                       # describe_chart never called
    assert stubbed["build"]["task_type"].task_type == "line_graph"
    assert stubbed["build"]["visual_description"].startswith("VERIFIED ANSWER KEY")
    assert "key says Butter 1986: 160" in stubbed["synthesis_visual"]
    assert result["chart_source"] == "answer_key"
    assert result["key_point_check"]["covered"] == 1 and result["key_point_check"]["accurate"] == 0
    assert parse_answer_key(SPREADS)


@pytest.mark.asyncio
async def test_task1_without_key_still_reads_image(stubbed):
    result = await gp.run_grading_pipeline("The chart shows aid.", ESSAY, "task1", "https://r2/x.png")
    assert result["chart_source"] == "image" and "key_point_check" not in result
