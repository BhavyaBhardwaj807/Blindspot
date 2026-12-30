"""Conservative numeric condition extraction for the supported scholarship attributes."""

import re
from decimal import Decimal

NUMBER = re.compile(
    r"(?<![\w.,])(?:₹\s*|rs\.?\s*|inr\s*)?"
    r"(?P<number>\d+(?:,\d+)*(?:\.\d+)?)"
    r"(?:\s*(?P<scale>crores?|cr\b|lakhs?|lacs?|करोड़|करोड|लाख))?"
    r"(?:\s*(?P<unit>%|percentile\b|percent\b|प्रतिशत|पर्सेंटाइल|years?\b|वर्ष|साल|saal\b))?"
    r"(?!\w|,\d|\.\d)",
    re.IGNORECASE,
)
# Longer negated phrases are matched before their positive substrings.
PREFIX = (
    (
        "gte",
        r"not less than|no less than|not below|at least|minimum(?: of)?|कम से कम|kam se kam|se kam nahi",
    ),
    (
        "lte",
        r"not more than|no more than|not greater than|no greater than|not above|not exceed(?:ing)?|at most|up to|maximum(?: of)?|अधिकतम|adhiktam",
    ),
    ("lt", r"strictly less than|less than|below|under"),
    ("gt", r"strictly more than|more than|greater than|above|over"),
)
SUFFIX = (
    (
        "gte",
        r"(?:से कम नहीं|se kam nahi|or (?:above|higher|more)|and (?:above|over)|ya (?:usse|us se) (?:zyada|adhik)|या (?:उससे )?(?:अधिक|ज्यादा)|\+)",
    ),
    (
        "lte",
        r"(?:or (?:below|lower|less)|and below|से अधिक नहीं|से ज्यादा नहीं|se (?:zyada|adhik) nahi|तक|tak)",
    ),
    ("lt", r"(?:से कम|se kam)"),
    ("gt", r"(?:से अधिक|से ज्यादा|se zyada|se adhik)"),
)


def comparator(before, after):
    before = before.rstrip(" *_:")
    after = after.lstrip(" *_:")
    prefix = None
    for op, pattern in PREFIX:
        match = re.search(r"(?:^|\b|(?<=[\u0900-\u097f]))(?:" + pattern + r")\s*$", before)
        if match:
            if re.search(r"\b(?:not|never|no)\s*$", before[: match.start()]):
                return None
            prefix = op
            break
    if prefix is None:
        for op, pattern in (
            ("gte", r">=|≥"),
            ("lte", r"<=|≤"),
            ("gt", r"(?<![<>=])>"),
            ("lt", r"(?<![<>=])<"),
        ):
            if re.search(r"(?:" + pattern + r")\s*$", before):
                prefix = op
                break
    for op, pattern in SUFFIX:
        if re.match(r"(?:" + pattern + r")(?:\b|(?=[\s.,;।*]|$)|(?<=[\u0900-\u097f]))", after):
            return op if prefix in {None, op} else None
    return prefix


def extract_numeric(line, span):
    if re.search(
        r"\?|not (?:required|necessary|mandatory)|अनिवार्य नहीं|ज़रूरी नहीं|zaroori nahi", line
    ):
        return []
    # Separate independent clauses only when the parts contain their own numbers.
    parts = re.split(r"\s*;\s*|\s+(?:and|और|aur)\s+", line)
    if (
        not re.search(r"\b(?:between|from)\b.*\binclusive\b", line)
        and len(parts) > 1
        and all(NUMBER.search(part) for part in parts)
    ):
        return [claim for part in parts for claim in extract_numeric(part, span)]
    hits = list(NUMBER.finditer(line))
    # Multiple numbers may be a range or an unrelated example. Only handle
    # explicitly inclusive ranges, otherwise abstain on the entire clause.
    if len(hits) > 1:
        english_range = (
            len(hits) == 2
            and re.search(r"\binclusive\b", line)
            and re.search(r"\b(?:between|from)\s*$", line[: hits[0].start()])
            and re.fullmatch(r"\s*(?:to|and|[-–])\s*", line[hits[0].end() : hits[1].start()])
        )
        local_range = (
            len(hits) == 2
            and re.fullmatch(r"\s*(?:से|se)\s*", line[hits[0].end() : hits[1].start()])
            and re.match(r"\s*(?:तक|tak\b)", line[hits[1].end() :])
        )
        if not (english_range or local_range):
            return []
        forced = ["gte", "lte"]
    else:
        forced = [None]
    result = []
    for index, hit in enumerate(hits):
        value = hit["number"]
        # Accept ungrouped, western, and Indian grouping only.
        integer = value.split(".")[0]
        if "," in integer and not (
            re.fullmatch(r"\d{1,3}(?:,\d{3})+", integer)
            or re.fullmatch(r"\d{1,2}(?:,\d{2})*,\d{3}", integer)
        ):
            continue
        magnitude = Decimal(value.replace(",", ""))
        scale = hit["scale"] or ""
        if scale in {"lakh", "lakhs", "lac", "lacs", "लाख"}:
            magnitude *= 100000
        elif scale in {"crore", "crores", "cr", "करोड़", "करोड"}:
            magnitude *= 10000000
        unit = hit["unit"] or (hits[-1]["unit"] if len(hits) == 2 else "") or ""
        op = forced[index] or comparator(line[: hit.start()], line[hit.end() :])
        if not op:
            continue
        income = bool(re.search(r"\bincome\b|आय|aamdani|कमाई", line))
        annual = bool(re.search(r"annual|per year|per annum|वार्षिक|सालाना|saalana|salana", line))
        monthly = bool(re.search(r"per month|monthly|मासिक|प्रति माह|mahine|mahina", line))
        attribute, normalized_unit = None, None
        if income and (scale or re.search(r"₹|rs\.?|inr|रुप", line) or magnitude >= 1000):
            attribute = (
                "parental_annual_income_inr"
                if re.search(r"parents|parental|माता-पिता", line)
                else "annual_family_income_inr"
            )
            normalized_unit = "INR/year" if annual != monthly else "INR/unspecified"
            if monthly and not annual:
                magnitude *= 12
        elif unit in {"percentile", "पर्सेंटाइल"}:
            attribute, normalized_unit = "class12_percentile", "percentile"
        elif unit in {"%", "percent", "प्रतिशत"}:
            if re.search(r"disab|दिव्यांग|viklang", line):
                attribute = "disability_percentage"
            elif re.search(r"marks|class.?12|अंक", line):
                attribute = "class12_marks_percentage"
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
                    "operator": op,
                    "period": "monthly" if monthly else "annual" if annual else None,
                    "normalized_value": str(magnitude),
                    "unit": normalized_unit,
                    "excerpt": span,
                    "checkable": normalized_unit != "INR/unspecified",
                }
            )
    return result
