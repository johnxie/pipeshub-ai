"""Which record a whole-document request is about, for the server to read into the first model call: one clear
target among the passages the retrieval returned (before any cut for the evidence or the read), or none (the model
keeps the fetch tool)."""

from __future__ import annotations

import pytest

from app.agents.chat_modes.setup import _unit_records, _whole_read_target
from app.utils.chat_helpers import build_block_web_url

LIST = "List every obligation in the register."


@pytest.mark.parametrize("records", [
    ["a"], ["a", "a"], ["a", "a", "a", "b"], ["a", "a", "b", "a", "a"], ["a", "b", "a", "a", "a"],
    ["a", "a", "a", "b", "c"],
])
def test_a_clear_majority_of_the_first_record_is_the_target(records: list[str]) -> None:
    assert _whole_read_target(LIST, records) == "a"


@pytest.mark.parametrize("records", [
    # Any 50/50 split, whichever comes first.
    ["a", "b"], ["a", "b", "a", "b"], ["a", "a", "b", "b"], ["a", "b", "b", "a"],
    # Below 60 % for the first record.
    ["a", "a", "b", "c", "d"], ["a", "a", "a", "b", "b"],
    # The first passage's record is not the majority.
    ["b", "a", "a", "a"], ["a", "b", "b"],
    # Another record more than half as large as the first.
    ["a", "a", "a", "b", "b", "a", "a"][:5],
    [],
])
def test_no_clear_majority_means_no_target(records: list[str]) -> None:
    assert _whole_read_target(LIST, records) is None


@pytest.mark.parametrize("request_text", [
    "Compare the action plan and the audit report.",
    "Summarize the differences between the 2026 and 2027 registers.",
    "List the obligations in both agreements.",
    "How does the plan differ from the audit?",
    "List the actions versus the findings.",
    "Contrast the management action plan with the internal audit report.",
    "Which is better, the management action plan or the internal audit report?",
    "Summarize the management action plan against the internal audit report.",
    "Summarize how the management action plan relates to the internal audit report.",
    "Summarize the management action plan and the internal audit report side by side.",
    "List all actions in the management action plan and all findings in the internal audit report.",
    "List every item of the management action plan and of the internal audit report.",
    "Summarize each of the supplier contracts.",
    "Summarize the relationship between the charter and the budget.",
])
def test_a_request_about_two_documents_has_no_target(request_text: str) -> None:
    assert _whole_read_target(request_text, ["a", "a", "a"]) is None


@pytest.mark.parametrize("request_text", [
    "Summarize the supply agreement SA-2027-004 between VBI and Ostrava Photonics.",
    "List all 14 actions in the management action plan for internal audit IA-2026-07 (Project Tidewatch), each with "
    "its owner.",
    "List every obligation of the Supplier recorded in the supplier obligations register for Ostrava Photonics.",
    "Summarize the board pack for the board meeting of 10 December 2026.",
])
def test_a_request_about_one_document_keeps_its_target(request_text: str) -> None:
    assert _whole_read_target(request_text, ["a", "a", "b"]) == "a"


def test_the_records_are_the_whole_retrieval_one_per_block_link() -> None:
    units = [
        {"block_web_url": build_block_web_url("https://app.test", r, i), "metadata": {"recordId": r}}
        for i, r in [(0, "a"), (1, "b"), (0, "a"), (2, "a"), (3, "b")]
    ]
    units.append({"block_web_url": "", "metadata": {"recordId": "c"}})
    assert _unit_records(units) == ["a", "b", "a", "b"]
