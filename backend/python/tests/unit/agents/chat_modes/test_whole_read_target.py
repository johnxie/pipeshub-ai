"""Which record a whole-document request is about, for the server to read into the first model call: one clear
target in this turn's evidence, or none (the model keeps the fetch tool)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from app.agents.agent_loop.private_turn import PROFILE_STATE_KEY
from app.agents.chat_modes.evidence import ShownPassage
from app.agents.chat_modes.private_mode import CLOUD_PROFILE
from app.agents.chat_modes.setup import _whole_read_target
from app.utils.chat_helpers import CitationRefMapper, build_block_web_url
from tests.unit.agents.actions.knowledge_graph.test_fetch_private_budget import _cpu


def _turn(*records: str, profile: Any = None) -> tuple[Any, list[ShownPassage]]:  # noqa: ANN401
    """A turn whose evidence shows one passage per entry of ``records``, in that order."""
    mapper = CitationRefMapper()
    units, passages = [], []
    for n, record in enumerate(records):
        url = build_block_web_url("https://app.test", record, n)
        units.append({"block_web_url": url, "metadata": {"recordId": record}})
        passages.append(ShownPassage(mapper.get_or_create_ref(url), record, "text", 10))
    state = {PROFILE_STATE_KEY: profile or _cpu(), "citation_ref_mapper": mapper, "final_results": units}
    return SimpleNamespace(tool_state=state), passages


LIST = "List every obligation in the register."


@pytest.mark.parametrize("records", [("a",), ("a", "a"), ("a", "a", "b"), ("a", "b", "a")])
def test_the_top_record_holding_most_passages_is_the_target(records: tuple[str, ...]) -> None:
    context, passages = _turn(*records)
    assert _whole_read_target(context, LIST, passages) == "a"


@pytest.mark.parametrize("records", [("a", "b"), ("a", "b", "b"), ("a", "b", "c"), ("a", "a", "b", "b")])
def test_no_record_holding_most_passages_means_no_target(records: tuple[str, ...]) -> None:
    context, passages = _turn(*records)
    assert _whole_read_target(context, LIST, passages) is None


@pytest.mark.parametrize("request_text", [
    "Compare the action plan and the audit report.",
    "Summarize the differences between the 2026 and 2027 registers.",
    "List the obligations in both agreements.",
    "How does the plan differ from the audit?",
    "List the actions versus the findings.",
])
def test_a_comparison_has_no_target_even_with_one_record_shown(request_text: str) -> None:
    context, passages = _turn("a", "a")
    assert _whole_read_target(context, request_text, passages) is None


def test_a_list_between_two_parties_of_one_document_still_has_its_target() -> None:
    context, passages = _turn("a", "a")
    assert _whole_read_target(context, "Summarize the supply agreement between VBI and Ostrava.", passages) == "a"


def test_outside_a_fixed_tool_profile_refs_resolve_to_nothing() -> None:
    context, passages = _turn("a", "a", profile=CLOUD_PROFILE)
    assert _whole_read_target(context, LIST, passages) is None


def test_no_evidence_no_target() -> None:
    context, _ = _turn()
    assert _whole_read_target(context, LIST, []) is None


def test_a_single_passage_off_a_fixed_tool_profile_names_no_record() -> None:
    context, passages = _turn("a", profile=CLOUD_PROFILE)
    assert _whole_read_target(context, LIST, passages) is None
