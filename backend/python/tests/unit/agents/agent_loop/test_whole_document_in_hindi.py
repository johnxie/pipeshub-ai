"""Hindi and Hinglish whole-document requests (summary, all, every, list, key points, risks) are judged so on a
fixed-tool Private turn, where the router's English check alone judged none of the Devanagari ones; cloud and the
standard profile keep the English check alone."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.agents.agent_loop.private_turn import (
    PROFILE_STATE_KEY,
    whole_document_in_hindi,
)
from app.agents.agent_loop.router import _whole_in_hindi
from app.agents.chat_modes.private_mode import CLOUD_PROFILE
from app.modules.agents.record_escalation.policy import needs_whole_document
from tests.unit.agents.actions.knowledge_graph.test_fetch_private_budget import _cpu

DEVANAGARI = [
    "हार्बरलाइन सर्विसेज़ ओवरव्यू का सारांश दो।",
    "हार्बरलाइन ओवरव्यू की हर मद की सूची दो।",
    "हार्बरलाइन ओवरव्यू का पूरा सारांश दो।",
    "हार्बरलाइन ओवरव्यू के सभी दायित्व क्या हैं?",
    "हार्बरलाइन ओवरव्यू के हर खंड का सारांश दो।",
    "पूरी रिपोर्ट का सारांश दो",
    "यात्रा नीति के सब नियम बताओ",
    "ऑडिट रिपोर्ट के मुख्य बिंदु बताओ",
    "इस योजना के सारे जोखिम बताओ",
    "प्रबंधन कार्य योजना की पूरी सूची दो",
    "अनुबंध के सभी खंडों का सार दो",
    "बोर्ड पैक का संपूर्ण विवरण दो",
    "नीति पुस्तिका 2027 के प्रत्येक नियम की सूची बनाओ",
    "आपूर्ति समझौते के सारे दायित्व गिनाओ",
    "रिलीज़ नोट्स 4.2 में हुए सभी बदलाव बताओ",
]
HINGLISH = [
    "Harbourline services overview ka summary do.",
    "Harbourline overview ke har item ki list do.",
    "Harbourline overview ka poora summary do.",
    "Harbourline overview ki saari obligations kya hain?",
    "Harbourline overview ke har section ka summary do.",
    "audit report ke saare findings batao",
    "travel policy ke sab rules batao",
    "plan ke mukhya bindu batao",
    "supply agreement ka pura saar do",
    "board pack ka khulasa do",
    "is report ke sabhi risks batao",
    "release notes 4.2 ke saare changes list karo",
    "contract ki poori summary chahiye",
    "handbook ke har chapter ka saransh do",
    "minutes ke saare decisions batao",
]
ORDINARY = [
    "Who owns action 3 in the management action plan?",
    "When is action 7 due?",
    "What is the notice period in the supply agreement?",
    "हार्बरलाइन का मालिक कौन है?",
    "एक्शन 3 की नियत तारीख क्या है?",
    "Harbourline ka owner kaun hai?",
    "action 7 kab due hai?",
    "notice period kitna hai?",
    "यात्रा नीति में होटल की सीमा क्या है?",
    "travel policy mein hotel limit kya hai?",
]


@pytest.mark.parametrize("request_text", DEVANAGARI)
def test_a_devanagari_whole_document_request(request_text: str) -> None:
    assert whole_document_in_hindi(request_text)


def test_hinglish_whole_document_requests_with_the_english_check() -> None:
    judged = [q for q in HINGLISH if needs_whole_document(None, q) or whole_document_in_hindi(q)]
    assert len(judged) == len(HINGLISH), sorted(set(HINGLISH) - set(judged))


@pytest.mark.parametrize("request_text", ORDINARY)
def test_an_ordinary_request_is_not(request_text: str) -> None:
    assert not whole_document_in_hindi(request_text)
    assert not needs_whole_document(None, request_text)


def test_only_a_fixed_tool_turn_reads_hindi_whole_document_requests() -> None:
    cpu = SimpleNamespace(tool_state={PROFILE_STATE_KEY: _cpu()})
    cloud = SimpleNamespace(tool_state={PROFILE_STATE_KEY: CLOUD_PROFILE})
    assert _whole_in_hindi(cpu, DEVANAGARI[5])
    assert not _whole_in_hindi(cloud, DEVANAGARI[5])
    assert not _whole_in_hindi(SimpleNamespace(tool_state={}), DEVANAGARI[5])
