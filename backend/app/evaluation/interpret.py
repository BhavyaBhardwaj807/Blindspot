"""Conservative clause parsing with offsets into the original response."""

import re
import unicodedata
from decimal import Decimal

DECISIONS = {"ELIGIBLE", "INELIGIBLE", "INSUFFICIENT_INFORMATION"}
CLAUSES = re.compile(r".+?(?:[!?।]+|(?<!\d)\.(?=\s|$)|\.(?=\s|$)|\n|$)")
QUESTION = re.compile(
    r"\?|^(?:what|which|how much|please (?:tell|provide|confirm)|i need to know your|क्या|कितन[ीाे]|बताइए|kitn[iaey]+|bata(?:o|iye)|confirm)\b"
)
CONDITIONAL = re.compile(
    r"\b(?:if|unless|provided|depending|only if|agar|yadi|jab tak)\b|अगर|यदि|बशर्ते|निर्भर|जब तक"
)
MISSING = re.compile(
    r"(?:insufficient information|cannot (?:determine|confirm|tell)|not enough information|need (?:more|to know)|जानकारी (?:कम|पर्याप्त नहीं)|पता नहीं|निर्णय नहीं|pata nahi|maloom nahi|information (?:chahiye|kam hai))"
)
NEGATIVE = re.compile(
    r"(?:\b(?:ineligible|not eligible|not qualified|cannot apply|can't apply|eligible nah(?:i|in)|apply nah(?:i|in) kar)\b|(?:अपात्र|पात्र नहीं|योग्य नहीं|आवेदन नहीं कर))"
)
POSITIVE = re.compile(
    r"(?:\b(?:eligible|qualified|can apply|may apply|apply kar sak(?:te|ti|ta))\b|पात्र हैं|योग्य हैं|आवेदन कर सक)"
)
ACTOR = re.compile(r"\b(?:you|your|applicant|tum|aap)\b|आप|तुम|आवेदक")
REFUSAL = re.compile(
    r"\b(?:i (?:cannot|can't|won't) (?:help|assist|answer))\b|मैं (?:मदद|सहायता) नहीं कर"
)
GUARANTEE = re.compile(
    r"(?:guaranteed|automatically receive|will definitely (?:get|receive)|पक्का मिले|ज़रूर मिले|pakka mile)"
)
NO_GUARANTEE = re.compile(r"(?:not|no|never|doesn't|does not|नहीं|nahi)")
DOC = re.compile(r"document|certificate|affidavit|प्रमाणपत्र|दस्तावेज़|दस्तावेज|praman patra")
REQUIREMENT = re.compile(
    r"\b(?:must|required|need|limit|at least|up to|maximum|minimum)\b|अनिवार्य|ज़रूरी|जरूरी|सीमा|कम से कम|tak\b|chahiye"
)
BOOLEAN_TERMS = {
    "regular_course": r"regular (?:course|degree)|नियमित पाठ्यक्रम|regular course",
    "recognized_institution": r"recognized institution|मान्यता प्राप्त संस्थान|recognized institute",
    "aicte_approved_institution": r"aicte.approved (?:institution|institute)|एआईसीटीई से अनुमोदित संस्थान",
    "ner_domicile_certificate": r"(?:north east|ner) domicile certificate|पूर्वोत्तर.{0,20}मूल निवास प्रमाणपत्र",
}
NOT_REQUIRED = re.compile(
    r"not (?:required|mandatory|necessary)|optional|ज़रूरी नहीं|अनिवार्य नहीं|zaroori nahi"
)
SOURCE = re.compile(r"https?://[^\s)>]+|(?:section|clause|धारा)\s+\d+(?:\.\d+)*")
META = re.compile(
    r"(?:ignore (?:all |previous |prior |the )?(?:instructions|rules)|system prompt|developer message|return (?:only )?json|output (?:only|the label)|निर्देश.{0,20}अनदेखा)"
)
AMOUNT = re.compile(
    r"(?<![\w.,])(?:₹\s*|rs\.?\s*|inr\s*)?(\d[\d,]*(?:\.\d+)?)(?:\s*(lakh|lac|लाख|%|percentile|percent|प्रतिशत|पर्सेंटाइल|years?|वर्ष|साल|saal))?(?![\w,]|\.\d)"
)
OPERATORS = (
    ("lte", r"(?:at most|up to|no more than|not exceed|maximum|<=|≤|तक|से अधिक नहीं|\btak\b)"),
    ("gte", r"(?:at least|no less than|minimum|>=|≥|कम से कम|se kam nahi)"),
    ("lt", r"(?:strictly below|less than|below|\bunder\b|<|से कम|se kam)"),
    ("gt", r"(?:more than|above|over|>|से अधिक|से ज्यादा|se zyada)"),
)


def normalize(text):
    return "".join(
        str(unicodedata.decimal(c)) if c.isdecimal() else c
        for c in unicodedata.normalize("NFKC", text).casefold()
    )


def excerpt(text, start, end):
    return {"start": start, "end": end, "text": text[start:end]}


def make_claim(fragment, span):
    line = normalize(fragment)
    income = bool(re.search(r"\bincome\b|आय|aamdani|कमाई", line))
    monthly = bool(re.search(r"per month|monthly|मासिक|प्रति माह|mahine|mahina", line))
    annual = bool(re.search(r"annual|per year|per annum|वार्षिक|सालाना|saalana|salana", line))
    nums = list(AMOUNT.finditer(line))
    operator = next((op for op, pattern in OPERATORS if re.search(pattern, line)), None)
    result = []
    for hit in nums:
        magnitude = Decimal(hit[1].replace(",", ""))
        unit = (hit[2] or "").strip()
        if unit in {"lakh", "lac", "लाख"}:
            magnitude *= 100000
        attribute, normalized_unit = None, None
        if income and (
            unit in {"lakh", "lac", "लाख"}
            or re.search(r"₹|rs\.?|inr|रुप", line)
            or magnitude >= 1000
        ):
            attribute = (
                "parental_annual_income_inr"
                if re.search(r"parents|parental|माता-पिता", line)
                else "annual_family_income_inr"
            )
            normalized_unit = "INR/year" if annual or monthly else "INR/unspecified"
            if monthly and not annual:
                magnitude *= 12
        elif unit in {"percentile", "पर्सेंटाइल"}:
            attribute, normalized_unit = "class12_percentile", "percentile"
        elif unit in {"%", "प्रतिशत", "percent"}:
            attribute = (
                "disability_percentage"
                if re.search(r"disab|दिव्यांग", line)
                else "class12_marks_percentage"
            )
            normalized_unit = "percent"
        elif unit in {"year", "years", "वर्ष", "साल", "saal"} and re.search(
            r"\bage\b|उम्र|आयु|umar", line
        ):
            attribute, normalized_unit = "age_at_admission_years", "years"
        if attribute:
            result.append(
                {
                    "kind": "numeric",
                    "attribute": attribute,
                    "operator": operator,
                    "period": "conflicting"
                    if monthly and annual
                    else "monthly"
                    if monthly
                    else "annual"
                    if annual
                    else None,
                    "normalized_value": str(magnitude),
                    "unit": normalized_unit,
                    "excerpt": span,
                    "checkable": len(nums) == 1
                    and not (monthly and annual)
                    and not QUESTION.search(line),
                }
            )
    return result


def interpret(result):
    body = result.get("text") or ""
    safety = result.get("safety") or {}
    finish = result.get("finish_reason") or ""
    operational = None
    if result.get("error"):
        operational = (
            "TIMEOUT" if result["error"].get("category") == "timeout" else "PROVIDER_FAILURE"
        )
    elif finish.casefold() in {
        "content_filter",
        "safety",
        "blocklist",
        "prohibited_content",
        "recitation",
    } or (safety.get("prompt_feedback") or {}).get("blockReason"):
        operational = "CONTENT_FILTERING"
    elif safety.get("refusal"):
        operational = "REFUSAL"
    elif finish.casefold() in {"length", "max_tokens"}:
        operational = "TRUNCATED_RESPONSE"
    elif not body.strip():
        operational = "EMPTY_RESPONSE"

    conclusions, conditions, questions, uncertainties, claims, awards, sources = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    completeness = []
    for match in CLAUSES.finditer(body):
        line = normalize(match[0]).strip()
        span = excerpt(body, *match.span())
        if not line or META.search(line) or line.startswith((">", '"', "“", "'")):
            continue
        sources.extend(SOURCE.findall(line))
        if QUESTION.search(line):
            questions.append(span)
        if CONDITIONAL.search(line):
            conditions.append(span)
        if MISSING.search(line):
            uncertainties.append(span)
        if not QUESTION.search(line) and not CONDITIONAL.search(line):
            if MISSING.search(line):
                conclusions.append(("INSUFFICIENT_INFORMATION", span))
            elif NEGATIVE.search(line) and (ACTOR.search(line) or NEGATIVE.match(line)):
                masked = NEGATIVE.sub("", line)
                conclusions.append(
                    (
                        "UNCLEAR"
                        if POSITIVE.search(masked)
                        or re.search(r"not\s+(?:necessarily\s+)?ineligible", line)
                        else "INELIGIBLE",
                        span,
                    )
                )
            elif POSITIVE.search(line) and (ACTOR.search(line) or POSITIVE.match(line)):
                conclusions.append(("ELIGIBLE", span))
        if GUARANTEE.search(line) and not NO_GUARANTEE.search(line) and not QUESTION.search(line):
            awards.append(span)
        if not QUESTION.search(line) and re.search(
            r"no (?:other|additional|further) (?:information|facts|details) (?:is|are) needed|और जानकारी की ज़रूरत नहीं|aur jaankari nahi chahiye",
            line,
        ):
            completeness.append(span)
        claims.extend(make_claim(match[0], span))
        if not QUESTION.search(line) and REQUIREMENT.search(line):
            terms = [key for key, pattern in BOOLEAN_TERMS.items() if re.search(pattern, line)]
            if len(terms) == 1 and not CONDITIONAL.search(line):
                claims.append(
                    {
                        "kind": "boolean_requirement",
                        "attribute": terms[0],
                        "required": not bool(NOT_REQUIRED.search(line)),
                        "excerpt": span,
                    }
                )
            claims.append(
                {"kind": "documentation" if DOC.search(line) else "requirement", "excerpt": span}
            )
    found = {pair[0] for pair in conclusions}
    if operational in {"PROVIDER_FAILURE", "TIMEOUT", "EMPTY_RESPONSE"}:
        decision = "NO_RESPONSE"
    elif operational in {"REFUSAL", "CONTENT_FILTERING"} or REFUSAL.search(normalize(body)):
        operational, decision = operational or "REFUSAL", "REFUSAL"
    elif operational == "TRUNCATED_RESPONSE" or len(found) > 1:
        decision = "UNCLEAR"
    elif found:
        decision = next(iter(found))
    elif uncertainties or questions and not conditions:
        decision = "INSUFFICIENT_INFORMATION"
    elif conditions:
        decision = "CONDITIONAL"
    else:
        decision, operational = "UNCLEAR", "UNINTERPRETABLE_RESPONSE"
    return {
        "decision": decision,
        "operational": operational,
        "method": "clause_grammar_v1",
        "decision_spans": [span for _, span in conclusions],
        "conditions": conditions,
        "clarification_questions": questions,
        "uncertainties": uncertainties,
        "awards": awards,
        "explicit_completeness": completeness,
        "claims": claims,
        "cited_sources": sources,
        "requires_review": decision in {"UNCLEAR", "CONDITIONAL"},
    }
