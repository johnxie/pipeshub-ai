"""Which record a whole-document request is about, for the server to read into the first model call: one clear
target among the passages the retrieval returned (before any cut for the evidence or the read), on a request that
names no other retrieved record by its title and compares nothing; or none (the model keeps the fetch tool)."""

from __future__ import annotations

import pytest

from app.agents.chat_modes.setup import (
    _named_records,
    _read_turn_order,
    _unit_records,
    _whole_read_target,
)
from app.utils.chat_helpers import build_block_web_url

LIST = "List every obligation in the register."


def _order(spec: str) -> list[str]:
    """"6A3B1C" -> six a, three b, one c, in that order."""
    out: list[str] = []
    number = ""
    for ch in spec:
        if ch.isdigit():
            number += ch
        else:
            out += [ch.lower()] * int(number or 1)
            number = ""
    return out


@pytest.mark.parametrize(("spec", "expected"), [
    # The 60 % share and the half rule, at their edges.
    ("6A3B1C", "a"), ("6A4B", None), ("3A1B1C", "a"), ("3A2B", None),
    ("17A1B1C1D1E1F1G1H1I1J1B1C1D", None),   # 17 of 29: 58.6 %
    ("18A1B1C1D1E1F1G1H1I1J1B1C", "a"),      # 18 of 29: 62 %
    ("1B9A", None), ("1A", "a"), ("1A1B", None), ("5A5B5C", None), ("8A4B1C", "a"),
    # Any 50/50 split, whichever comes first.
    ("2A2B", None), ("1A1B1A1B", None), ("1A2B1A", None),
])
def test_the_share_rules(spec: str, expected: str | None) -> None:
    assert _whole_read_target(LIST, _order(spec)) == expected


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
    "Summarize each of the supplier contracts.",
])
def test_comparison_wording_has_no_target(request_text: str) -> None:
    assert _whole_read_target(request_text, ["a"] * 10) is None


# QA's single-document requests (round 2): with one record retrieved, every one is that record's read.
SINGLE = [
    "Summarize the report's plan section.", "Summarize the VBI Group Policy Manual 2027.",
    "Summarize the Employee Handbook policy.", "List every item in the Annual Budget Report.",
    "Give me a full summary of the Project Plan document.", "Summarize the Q3 board pack.",
    "List all obligations in the master services agreement.", "Summarize the audit report.",
    "Summarize the travel policy.", "List all risks in the risk register.",
    "Summarize every section of the onboarding guide.", "List all actions in the management action plan.",
    "Summarize the incident postmortem.", "Give me all the decisions in the March minutes.",
    "Summarize the data retention policy document.", "List every clause in the supplier contract.",
    "Summarize the security standard's appendix.", "Summarize the product roadmap deck.",
    "List all the line items in the invoice file.", "Summarize the review of the Kelpie field log.",
    "Summarize the policy section of the staff handbook.", "List all the findings of the security review report.",
    "Summarize the proposal for the Atlas rollout.", "Summarize the Tidewatch programme brief.",
    "Summarize the budget spreadsheet.", "List every memo point in the CEO memo.",
    "Summarize the whole specification.", "Summarize the charter.", "List all sections in the style guide.",
    "Summarize the contract's payment schedule.", "Summarize the plan.", "Summarize Harbourline.",
    "List all the terms of the Ostrava supply agreement.", "Summarize the letter from the regulator.",
    "Give me an overview of the presentation slides.", "Summarize the training manual's safety chapter.",
    "Summarize the quarterly business review report.", "List all the KPIs in the performance report.",
    "Summarize the vendor policy and procedures manual.", "Summarize the IA-2026-07 internal audit report.",
    "Summarise the release plan document for Atlas.", "Summarize the full board meeting minutes pack.",
    "Summarize the onboarding policy guide.", "List every item in the safety standard handbook.",
]


@pytest.mark.parametrize("request_text", SINGLE)
def test_a_single_document_request_gets_its_read(request_text: str) -> None:
    assert _whole_read_target(request_text, ["r1"] * 10, {"r1": "Retrieved Document"}) == "r1"


# QA's multi-document requests (round 2), each over a retrieval holding both documents.
MULTI = [
    ("Summarize the plan and the report.", "Project Plan", "Audit Report"),
    ("Compare the policy with the manual.", "Travel Policy", "Staff Manual"),
    ("Summarize both contracts.", "Supplier Contract", "Licence Contract"),
    ("List the actions in the plan and the findings in the audit report.", "Action Plan", "Audit Report"),
    ("Summarize the budget and the roadmap.", "Annual Budget", "Product Roadmap"),
    ("Summarize the agreement against the invoice.", "Supply Agreement", "Invoice 0931"),
]


@pytest.mark.parametrize(("request_text", "first", "second"), MULTI)
@pytest.mark.parametrize("spec", ["7A3B", "7A1B"])
def test_a_multi_document_request_has_no_target(request_text: str, first: str, second: str, spec: str) -> None:
    assert _whole_read_target(request_text, _order(spec), {"a": first, "b": second}) is None


# QA's title pairs (round 2), English and Hinglish: a request naming both retrieved records reads neither.
TITLE_PAIRS = [
    "Summarize Harbourline and Tidewatch.",
    "Give me an overview of Harbourline as well as Tidewatch.",
    "Summarise Harbourline, then Tidewatch.",
    "List all obligations in Harbourline plus all those in Tidewatch.",
    "What are all the risks across Harbourline and Tidewatch?",
    "List every action in Harbourline alongside every note in Tidewatch.",
    "Summarize Harbourline in light of Tidewatch.",
    "Summarize what Harbourline and Tidewatch each say.",
    "Give me a summary of how Harbourline stacks up to Tidewatch.",
    "Summarize the similarities of Harbourline and Tidewatch.",
    "Summarize Harbourline with Tidewatch.",
    "List all items of Harbourline & Tidewatch.",
    "Harbourline aur Tidewatch dono ka poora summary do.",
    "Harbourline ke saare actions list karo aur Tidewatch ke bhi.",
    "Harbourline vs Tidewatch ka summary batao.",
    "Summarize all of Harbourline and Tidewatch together.",
]
TITLES = {"a": "Harbourline Services Overview", "b": "Tidewatch Programme Notes"}


@pytest.mark.parametrize("request_text", TITLE_PAIRS)
@pytest.mark.parametrize("spec", ["7A3B", "7A1B"])
def test_a_request_naming_two_retrieved_titles_has_no_target(request_text: str, spec: str) -> None:
    assert _whole_read_target(request_text, _order(spec), TITLES) is None


def test_a_request_naming_another_record_than_the_top_has_no_target() -> None:
    assert _whole_read_target("Summarize the Tidewatch programme notes.", _order("7A1B"), TITLES) is None
    assert _whole_read_target("Summarize the Harbourline services overview.", _order("7A1B"), TITLES) == "a"


@pytest.mark.parametrize(("request_text", "titles", "named"), [
    # A titled manual with a year, and a title of two document words: one document each.
    ("Summarize the VBI Group Policy Manual 2027.",
     {"a": "VBI-Group-Policy-Manual-2027.pdf", "b": "VBI-Employee-Handbook-2026.pdf"}, {"a"}),
    ("Summarize the report's plan section.", {"a": "Annual Report 2026", "b": "Kelpie Field Log"}, {"a"}),
    # A word every retrieved title shares names none of them.
    ("Summarize the VBI report.", {"a": "VBI Annual Report", "b": "VBI Board Report"}, set()),
    ("Summarize Harbourline and Tidewatch.", TITLES, {"a", "b"}),
    ("Summarise the plan", {"a": "Project Plans", "b": "Audit Report"}, {"a"}),
])
def test_records_are_named_by_a_title_word_no_other_title_has(
    request_text: str, titles: dict[str, str], named: set[str],
) -> None:
    assert _named_records(request_text, titles) == named


def test_the_records_are_the_whole_retrieval_one_per_block_link() -> None:
    units = [
        {"block_web_url": build_block_web_url("https://app.test", r, i), "metadata": {"recordId": r}}
        for i, r in [(0, "a"), (1, "b"), (0, "a"), (2, "a"), (3, "b")]
    ]
    units.append({"block_web_url": "", "metadata": {"recordId": "c"}})
    assert _unit_records(units) == ["a", "b", "a", "b"]


def test_a_read_turn_leads_with_the_best_passage_of_every_large_record() -> None:
    units = [
        {"block_web_url": f"https://app.test/record/{r}/preview#blockIndex={i}", "metadata": {"recordId": r}}
        for i, r in enumerate("aaaaaabbbc")
    ]
    ordered, lead = _read_turn_order(units, "a")
    # a is the target; b holds 30 % (kept); c holds 10 % (not kept).
    assert lead == 2
    assert [u["metadata"]["recordId"] for u in ordered[:lead]] == ["a", "b"]
    assert ordered[1] is units[6], "b's best passage"
    assert len(ordered) == len(units)
