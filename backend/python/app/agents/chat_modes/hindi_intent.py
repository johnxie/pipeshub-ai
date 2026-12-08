"""Whether a Hindi or Hinglish request asks about a whole document (a summary, every item, a list, the key points), on
a fixed-tool Private turn, where the router's own check (`record_escalation.policy.needs_whole_document`) reads English
only.

A word alone decides nothing: "पूरा नाम", "har mahine" and "pure profit" are pinpoint questions. The rule is
structural, on whole words (letters with their combining marks, so Devanagari words stay whole):

- a quantifier (सब, सभी, हर, पूरा, sab, saare, har, poora, …) counts only when a document, part or list word follows
  within two words ("हर शर्त", "पूरी प्रस्तुति", "saare rules");
- a summary word (सारांश, सार, निचोड़, saransh, saar, khulasa, …) counts only beside a request verb (दो, बताओ, do,
  batao, …) and not in a who or when question about it ("सारांश किसने लिखा?");
- "मुख्य बिंदु", a doubled question ("क्या-क्या लिखा है", "कौन-कौन सी मदें") and "संक्षेप में" / "short mein" count
  as they are;
- Latin words count only in a request with Hinglish function words (ka, ki, ke, mein, …): plain English stays with the
  English check alone.
"""

from __future__ import annotations

from typing import Final

import regex

_WORD_RE: Final = regex.compile(r"[\p{L}\p{M}\p{N}‍]+")
_DEVANAGARI_RE: Final = regex.compile(r"\p{Devanagari}")

QUANTIFIERS: Final = frozenset({
    "सब", "सभी", "हर", "पूरा", "पूरी", "पूरे", "सारे", "सारी", "सारा", "समस्त", "संपूर्ण", "प्रत्येक",
    "sab", "sabhi", "saare", "saari", "saara", "sare", "sari", "har", "poora", "pura", "poori", "puri", "poore",
    "pure", "sampurn", "samast", "pratyek",
})
# Words naming a document, a part of one, or its items: what a quantifier must be about.
DOCUMENT_WORDS: Final = frozenset({
    "रिपोर्ट", "दस्तावेज़", "दस्तावेज", "फ़ाइल", "फाइल", "योजना", "खंड", "खंडों", "अध्याय", "अध्यायों", "बिंदु",
    "बिंदुओं", "मद", "मदें", "मदों", "दायित्व", "दायित्वों", "निष्कर्ष", "निष्कर्षों", "जोखिम", "जोखिमों", "नियम",
    "नियमों", "शर्त", "शर्तें", "शर्तों", "बदलाव", "बदलावों", "चरण", "चरणों", "लक्ष्य", "लक्ष्यों", "निर्णय",
    "निर्णयों", "नीति", "मैनुअल", "समझौता", "समझौते", "अनुबंध", "प्रस्तुति", "कार्यवृत्त", "मानक", "पुस्तिका",
    "रजिस्टर", "रोडमैप", "बजट", "जानकारी", "विवरण", "सूची", "प्रावधान", "प्रावधानों", "पन्ने", "पृष्ठ",
    "document", "documents", "report", "reports", "file", "files", "plan", "section", "sections", "chapter",
    "chapters", "items", "item", "obligations", "findings", "risks", "rules", "terms", "changes", "actions",
    "phases", "goals", "decisions", "points", "policy", "manual", "agreement", "contract", "presentation",
    "minutes", "standard", "handbook", "register", "roadmap", "deck", "slides", "pages", "clauses", "list",
    "shart", "sharten", "niyam", "jaankari", "jankari", "vivran", "adhyay", "bindu", "soochi", "suchi",
})
SUMMARY_WORDS: Final = frozenset({
    "सारांश", "सार", "निचोड़", "saransh", "saar", "khulasa", "nichod",
})
REQUEST_VERBS: Final = frozenset({
    "दो", "दें", "दीजिए", "दीजिये", "बताओ", "बताइए", "बताइये", "बताएं", "लिखो", "निकालो", "गिनाओ", "समझाओ",
    "चाहिए", "करो", "कीजिए",
    "do", "dijiye", "batao", "bataiye", "batayein", "likho", "nikalo", "ginao", "samjhao", "chahiye", "karo",
    "kijiye",
})
# A who or when question about a summary is not a request for one.
_ABOUT_IT: Final = frozenset({"किसने", "कौन", "कब", "किसका", "किसकी", "kisne", "kaun", "kab", "kiska", "kiski"})
_PAIRS: Final = frozenset({("मुख्य", "बिंदु"), ("mukhya", "bindu"), ("संक्षेप", "में"), ("short", "mein")})
_DOUBLED: Final = frozenset({"क्या", "कौन", "kya", "kaun"})
# Words of a Hinglish sentence an English one does not use.
_HINGLISH: Final = frozenset({
    "ka", "ki", "ke", "mein", "me", "do", "batao", "kya", "hai", "hain", "karo", "ko", "se", "aur", "bhi", "wala",
    "wali", "chahiye", "dijiye", "bataiye", "samjhao", "kitna", "kitni", "kaun", "kab", "kis",
})
_WINDOW: Final = 2


def whole_document_in_hindi(request_text: str) -> bool:
    """Whether a Hindi or Hinglish request asks about a whole document (see the module's rule)."""
    words = _WORD_RE.findall(request_text.casefold())
    if not words:
        return False
    # Latin words count only in a Hinglish request: "pure", "sari", "har" in English do not.
    if not _DEVANAGARI_RE.search(request_text) and not _HINGLISH.intersection(words):
        return False
    for i, word in enumerate(words):
        if word in QUANTIFIERS:
            after = words[i + 1: i + 1 + _WINDOW]
            if any(w in DOCUMENT_WORDS or w in SUMMARY_WORDS for w in after):
                return True
    if any(pair in _PAIRS for pair in zip(words, words[1:])):
        return True
    if any(a == b and a in _DOUBLED for a, b in zip(words, words[1:])):
        return True
    asked = set(words)
    return bool(asked & SUMMARY_WORDS) and bool(asked & REQUEST_VERBS) and not asked & _ABOUT_IT


__all__ = ["whole_document_in_hindi"]
