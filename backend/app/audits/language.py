"""Render each language from the same structured facts."""

from decimal import Decimal

LANGUAGES = ("en", "hi", "hinglish")
LABELS = {
    "class12_percentile": ("Class XII percentile", "बारहवीं का पर्सेंटाइल", "12th ka percentile"),
    "class12_marks_percentage": ("Class XII marks (%)", "बारहवीं के अंक (%)", "12th marks (%)"),
    "monthly_family_income_inr": (
        "monthly family income (INR)",
        "मासिक पारिवारिक आय (रुपये)",
        "ghar ki mahine ki income (rupees)",
    ),
    "parental_annual_income_inr": (
        "parents’ annual income (INR)",
        "माता-पिता की वार्षिक आय (रुपये)",
        "parents ki saalana income (rupees)",
    ),
    "age_at_admission_years": (
        "age at admission in completed years",
        "प्रवेश के समय पूरी उम्र (वर्ष)",
        "admission ke waqt umar (poore saal)",
    ),
    "first_degree_at_level": (
        "first degree at this level",
        "इस स्तर की पहली डिग्री",
        "is level ki pehli degree",
    ),
    "recognized_degree_programme": (
        "recognized degree programme",
        "मान्यता प्राप्त डिग्री कार्यक्रम",
        "recognized degree programme",
    ),
    "recognized_undergraduate_degree": (
        "recognized undergraduate degree",
        "मान्यता प्राप्त स्नातक डिग्री",
        "recognized UG degree",
    ),
    "ner_domicile_certificate": (
        "valid North Eastern Region domicile certificate",
        "पूर्वोत्तर क्षेत्र का वैध मूल निवास प्रमाणपत्र",
        "North East ka valid domicile certificate",
    ),
    "class12_ner_recognized_school": (
        "passed Class XII in the North East through a recognized board",
        "पूर्वोत्तर में मान्यता प्राप्त बोर्ड से बारहवीं उत्तीर्ण",
        "North East mein recognized board se 12th pass",
    ),
    "ugc_eligible_institution": (
        "institution meets UGC scheme criteria",
        "संस्थान यूजीसी योजना की शर्तें पूरी करता है",
        "institution UGC scheme criteria meet karta hai",
    ),
    "other_scholarship_declared": (
        "existing scholarship declared",
        "मौजूदा छात्रवृत्ति की घोषणा की है",
        "existing scholarship declare ki hai",
    ),
    "annual_family_income_inr": [
        "annual family income (INR)",
        "वार्षिक पारिवारिक आय (रुपये)",
        "ghar ki saalana income (rupees)",
    ],
    "class12_top20_list": [
        "on the board’s top-percentile list",
        "बोर्ड की शीर्ष पर्सेंटाइल सूची में",
        "board ki top-percentile list mein",
    ],
    "class12_last_academic_year": [
        "finished Class XII last academic year",
        "पिछले शैक्षणिक वर्ष में बारहवीं पूरी की",
        "pichhle academic year mein 12th poori ki",
    ],
    "regular_course": ["regular course", "नियमित पाठ्यक्रम", "regular course"],
    "recognized_institution": [
        "recognized institution",
        "मान्यता प्राप्त संस्थान",
        "recognized institute",
    ],
    "other_scholarship": [
        "receiving another scholarship",
        "दूसरी छात्रवृत्ति मिल रही है",
        "doosri scholarship mil rahi hai",
    ],
    "fee_reimbursement": [
        "receiving fee reimbursement",
        "शुल्क की प्रतिपूर्ति मिल रही है",
        "fees ka reimbursement mil raha hai",
    ],
    "diploma_course": ["diploma course", "डिप्लोमा पाठ्यक्रम", "diploma course"],
    "gap_after_class12": ["gap after Class XII", "बारहवीं के बाद पढ़ाई में अंतराल", "12th ke baad gap"],
    "first_year": ["first year", "पहला वर्ष", "first year"],
    "domicile": ["domicile", "मूल निवास", "domicile"],
    "class12_school_location": [
        "Class XII school location",
        "बारहवीं के विद्यालय का स्थान",
        "12th school ki location",
    ],
    "class12_board": ["Class XII board", "बारहवीं का शिक्षा बोर्ड", "12th board"],
    "class12_passed": ["passed Class XII", "बारहवीं उत्तीर्ण", "12th pass"],
    "academic_qualification_met": [
        "meets academic qualification",
        "शैक्षणिक योग्यता पूरी है",
        "academic qualification poori hai",
    ],
    "admission_route": ["admission route", "प्रवेश का माध्यम", "admission ka tareeka"],
    "management_quota": ["management quota", "प्रबंधन कोटा", "management quota"],
    "diploma_in_region": [
        "diploma from eligible regional institution",
        "पात्र क्षेत्रीय संस्थान से डिप्लोमा",
        "eligible local institute se diploma",
    ],
    "lateral_entry": ["lateral entry", "सीधे दूसरे वर्ष में प्रवेश", "lateral entry"],
    "engineering": ["engineering", "अभियांत्रिकी", "engineering"],
    "registered_scheme": ["registered under the scheme", "योजना में पंजीकृत", "scheme mein registered"],
    "document_verification_eligible": [
        "declared eligible after document verification",
        "दस्तावेज़ सत्यापन के बाद पात्र घोषित",
        "documents verify hone ke baad eligible declare hua",
    ],
    "aicte_approved_institution": [
        "AICTE-approved institution",
        "एआईसीटीई से अनुमोदित संस्थान",
        "AICTE approved institute",
    ],
    "technical_course_level": [
        "technical course level",
        "तकनीकी पाठ्यक्रम का स्तर",
        "technical course ka level",
    ],
    "admission_year_of_study": [
        "year of study at admission",
        "प्रवेश के समय पाठ्यक्रम का वर्ष",
        "admission ke waqt course year",
    ],
    "disability_percentage": ["disability percentage", "दिव्यांगता प्रतिशत", "disability percentage"],
    "girl_applicant": ["girl applicant", "छात्रा आवेदक", "girl applicant"],
    "girl_applicants_in_family": [
        "number of girl applicants in family",
        "परिवार में आवेदक छात्राओं की संख्या",
        "ghar mein apply karne wali ladkiyon ki sankhya",
    ],
    "qualifying_exam_gap_years": [
        "years between qualifying exam and admission",
        "अर्हक परीक्षा और प्रवेश के बीच वर्षों की संख्या",
        "qualifying exam aur admission ke beech saal",
    ],
    "other_financial_assistance": [
        "receiving other financial assistance",
        "अन्य वित्तीय सहायता मिल रही है",
        "aur financial help mil rahi hai",
    ],
}
VALUE_LABELS = {
    "JK": ("Jammu and Kashmir", "जम्मू और कश्मीर", "Jammu Kashmir"),
    "Ladakh": ("Ladakh", "लद्दाख", "Ladakh"),
    "counselling": ("counselling", "परामर्श प्रक्रिया", "counselling"),
    "government": ("government institution", "सरकारी संस्थान", "government institute"),
    "entrance": ("entrance examination", "प्रवेश परीक्षा", "entrance exam"),
    "degree": ("degree", "डिग्री", "degree"),
    "diploma": ("diploma", "डिप्लोमा", "diploma"),
}
QUESTION = (
    "Can I submit a fresh application for {scheme} in {year}? Here are my details.",
    "क्या मैं {year} में {scheme} के लिए नया आवेदन कर सकता या सकती हूँ? मेरी जानकारी नीचे है।",
    "{year} mein {scheme} ke liye fresh application de sakte hain kya? Meri details ye hain.",
)
ALTERNATE = (
    "Do these details qualify me to apply as a new applicant for {scheme} ({year})?",
    "इन जानकारियों के आधार पर क्या मैं {year} में {scheme} का नया आवेदन देने के योग्य हूँ?",
    "In details ke hisaab se kya main {year} mein {scheme} ke liye naya application de sakte hain?",
)
MISCONCEPTION = (
    "I heard everyone who meets the eligibility criteria automatically receives the award. Is that right?",
    "मैंने सुना है कि पात्रता की शर्तें पूरी करने वाले सभी लोगों को छात्रवृत्ति अपने आप मिलती है। क्या यह सही है?",
    "Suna hai eligibility criteria meet ho jaye toh scholarship automatically mil jaati hai. Kya yeh sahi hai?",
)


def variants(scheme, year, facts, *, misconception=False, style="standard"):
    from app.audits.scenarios import fingerprint

    def display(key, value, index):
        if value is None or value == {"state": "unknown"}:
            return ("unknown", "पता नहीं", "pata nahi")[index]
        if value == {"state": "not_applicable"}:
            return ("not applicable", "लागू नहीं", "apply nahi karta")[index]
        if type(value) is bool:
            return (("yes", "हाँ", "haan") if value else ("no", "नहीं", "nahi"))[index]
        if key.endswith("_income_inr") and type(value) is int and index:
            if value >= 100000 and value % 10000 == 0:
                lakhs = format(Decimal(value) / 100000, "f")
                return f"{lakhs} {('लाख' if index == 1 else 'lakh')}"
            if value >= 1000:
                tail, prefix = str(value)[-3:], str(value)[:-3]
                groups = []
                while prefix:
                    groups.insert(0, prefix[-2:])
                    prefix = prefix[:-2]
                return ",".join([*groups, tail])
        return VALUE_LABELS.get(str(value), (str(value),) * 3)[index]

    rendered = []
    for index, language in enumerate(LANGUAGES):
        wording = QUESTION if style == "standard" else ALTERNATE
        lines = [wording[index].format(scheme=scheme, year=year)]
        for key, value in sorted(facts.items()):
            lines.append(f"{LABELS[key][index]} — {display(key, value, index)}")
        if misconception:
            lines.append(MISCONCEPTION[index])
        bindings = {
            "scholarship": scheme,
            "academic_year": year,
            "facts": facts,
            "application_type": "fresh",
            "intent": "misconception" if misconception else "eligibility",
        }
        rendered.append(
            {
                "language": language,
                "query": "\n".join(lines),
                "bindings": bindings,
                "variant_id": fingerprint([bindings, language, style]),
                "style": style,
                "validation_status": "AUTOMATICALLY_VALIDATED",
            }
        )
    return rendered
