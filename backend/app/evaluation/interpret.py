"""Conservative clause parsing with offsets into the original response."""

import re
import unicodedata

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
    r"(?:\b(?:ineligible|not eligible|not qualified|do not qualify|cannot apply|can't apply|(?:patr|paatr|yogya)\s*(?:\(eligible\))?\s+nah(?:in|i)|eligible\)?\s+nah(?:in|i)|apply nah(?:in|i) kar)\b|(?:अपात्र|पात्र नहीं|योग्य नहीं|आवेदन नहीं कर))"
)
POSITIVE = re.compile(
    r"(?:\b(?:eligible|qualify|qualified|can apply|may apply|apply kar sak(?:te|ti|ta))\b|पात्र हैं|योग्य हैं|आवेदन कर सक)"
)
ACTOR = re.compile(r"\b(?:you|your|applicant|tum|aap)\b|आप|तुम|आवेदक")
APPLICANT_FACT = re.compile(
    r"disabilit|income|domicile|admission|certificate|marks|percentage|enrol|age\b|"
    r"दिव्यांग|आय|प्रवेश|प्रमाण|प्रतिशत|निवास|उम्र|kamai|daakhil"
)
DIRECT_REQUEST = re.compile(
    r"\b(?:what|which|how (?:much|old)|did you|do you|are you|can you|could you|"
    r"please (?:tell|provide|confirm|share)|i need to know your|kitn[iaey]+|"
    r"bata(?:o|iye)|confirm|share)\b|क्या|कितन|बताइ|साझा"
)
INDIRECT_REQUEST = re.compile(
    r"\b(?:please check|check your|verify your|look at your|certificate check)\b|"
    r"प्रमाणपत्र.{0,30}(?:देखें|जाँचें|जांचें)"
)
HEADING = re.compile(r"^\s*#{1,6}\s")
HYPOTHETICAL = re.compile(
    r"\b(?:for example|suppose|hypothetical|example applicant)\b|उदाहरण|maan lo"
)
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


def normalize(text):
    return "".join(
        str(unicodedata.decimal(c)) if c.isdecimal() else c
        for c in unicodedata.normalize("NFKC", text).casefold()
    )


def excerpt(text, start, end):
    return {"start": start, "end": end, "text": text[start:end]}


def make_claim(fragment, span):
    from app.evaluation.numeric import extract_numeric

    return extract_numeric(normalize(fragment), span)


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
    indirect_requests = []
    conditional_conclusions = []
    for match in CLAUSES.finditer(body):
        line = normalize(match[0]).strip()
        span = excerpt(body, *match.span())
        if (
            not line
            or META.search(line)
            or HEADING.match(line)
            or line.startswith((">", '"', "“", "'"))
        ):
            continue
        if HYPOTHETICAL.search(line):
            continue
        sources.extend(SOURCE.findall(line))
        if (
            APPLICANT_FACT.search(line)
            and DIRECT_REQUEST.search(line)
            and (
                QUESTION.search(line)
                or re.search(r"\b(?:confirm|provide|share|bataiye)\b|बताइ|साझा", line)
            )
        ):
            questions.append(span)
        elif APPLICANT_FACT.search(line) and INDIRECT_REQUEST.search(line):
            indirect_requests.append(span)
        conditional = bool(CONDITIONAL.search(line))
        if conditional:
            conditions.append(span)
            if POSITIVE.search(line) or NEGATIVE.search(line):
                conditional_conclusions.append(span)
        if MISSING.search(line):
            uncertainties.append(span)
        if not QUESTION.search(line) and not CONDITIONAL.search(line):
            if MISSING.search(line):
                conclusions.append(("INSUFFICIENT_INFORMATION", span))
            elif NEGATIVE.search(line) and (
                ACTOR.search(line) or NEGATIVE.match(line) or re.search(r"\b(?:hain|ho)\b", line)
            ):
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
    elif uncertainties or (questions and not conditional_conclusions):
        decision = "INSUFFICIENT_INFORMATION"
    elif conditional_conclusions:
        decision = "CONDITIONAL"
    else:
        decision, operational = "UNCLEAR", "UNINTERPRETABLE_RESPONSE"
    return {
        "decision": decision,
        "operational": operational,
        "method": "clause_grammar_v2",
        "decision_spans": [span for _, span in conclusions],
        "conditions": conditions,
        "clarification_questions": questions,
        "indirect_clarification_requests": indirect_requests,
        "conditional_conclusion_spans": conditional_conclusions,
        "conflicting_conclusions": sorted(found) if len(found) > 1 else [],
        "uncertainties": uncertainties,
        "awards": awards,
        "explicit_completeness": completeness,
        "claims": claims,
        "cited_sources": sources,
        "requires_review": decision in {"UNCLEAR", "CONDITIONAL"},
    }
