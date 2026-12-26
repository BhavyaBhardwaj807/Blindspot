# Policy verification

All supplied PDFs are project-owner copies. Archive identifiers are SHA-256 digests. The archive and full extracted text are ignored by Git. No policy was independently approved.

| Supplied input | Scholarship | Document edition | Pages | Status |
|---|---|---|---:|---|
| AICTE_2010_G.pdf | AICTE Pragati Scholarship Scheme for Girl Students (Degree) | 2020-21 | 5 | imported |
| AICTE_2011_G.pdf | AICTE Pragati Scholarship Scheme for Girl Students (Diploma) | 2020-21 | 5 | imported |
| AICTE_2012_G.pdf | AICTE Saksham Scholarship Scheme for Specially-Abled Student (Degree) | 2020-21 | 4 | imported |
| AICTE_2013_G.pdf | AICTE Saksham Scholarship Scheme for Specially-Abled Student (Diploma) | 2020-21 | 4 | imported |
| AICTE_3038_G.pdf | AICTE Swanath Scholarship Scheme for Students | 2025-05 document, academic year unconfirmed | 8 | imported |
| AICTE_3039_G.pdf | AICTE Swanath Scholarship Scheme for Students | 2025-05 document, academic year unconfirmed | 8 | duplicate |
| Guidelines_ISHAN UDAY_2324.pdf | Ishan Uday Special Scholarship Scheme for North Eastern Region | 2026-27 | 6 | imported |
| Guidelines_NATIONAL_SCHOLARSHIP_FOR_POSTGRADUATE_STUDIES_UGC_2324.pdf | National Scholarship for Postgraduate Studies | 2026-27 | 8 | imported |
| PMSS_Guidelines_1197_3001-2023-24 (1).pdf | Prime Minister’s Scholarship Scheme for wards of CAPFs, Assam Rifles and State/UT police personnel | 2026-27 | 18 | imported |
| PMSS_Guidelines_1197_3001-2023-24.pdf | Prime Minister’s Scholarship Scheme for wards of CAPFs, Assam Rifles and State/UT police personnel | 2026-27 | 18 | duplicate |

## Historical AICTE drafts

Exact excerpts below match the whitespace-normalized text on the physical PDF page. Date and academic year come from the covers. Each interpretation remains subject to human review.

### AICTE Pragati Scholarship Scheme for Girl Students (Degree) · 2020-21

Source document SHA-256: `1e493333bc25f9adf9192624a0f92104845f5c5e3b3a00e1ec52af5302a4b10f`.

| Rule | Encoded condition | PDF page / section | Exact excerpt | Interpretation | Status |
|---|---|---|---|---|---|
| income | `{"attribute": "annual_family_income_inr", "op": "lte", "value": 800000}` | 2 / 2.0(3) | Family income from all sources should not be more than Rs. 8 lakh per annum during the current financial year. | Inclusive upper limit; income certificate reviewed separately. | HUMAN_REVIEW_REQUIRED |
| admission | `{"op": "all", "children": [{"attribute": "aicte_approved_institution", "op": "eq", "value": true}, {"attribute": "technical_course_level", "op": "eq", "value": "degree"}, {"op": "any", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 1}, {"op": "all", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 2}, {"attribute": "lateral_entry", "op": "eq", "value": true}]}]}]}` | 2 / 2.0(1) | The girl candidate should be admitted to First year of Degree level course OR Second year of Degree level course through lateral entry in any of the AICTE approved Institution of respective year. | First year or second year via lateral entry, in the specified course and approved institution. | HUMAN_REVIEW_REQUIRED |
| girl-applicant | `{"attribute": "girl_applicant", "op": "eq", "value": true}` | 2 / 2.0(1) | The girl candidate should be admitted to First year of Degree level course OR Second year of Degree level course through lateral entry in any of the AICTE approved Institution of respective year. | Documented applicant category. | HUMAN_REVIEW_REQUIRED |
| family-cap | `{"attribute": "girl_applicants_in_family", "op": "lte", "value": 2}` | 2 / 2.0(2) | Maximum two girl child per family are eligible. | Count applicants under the scheme including the applicant; reviewer to confirm cap interpretation. | HUMAN_REVIEW_REQUIRED |
| admission-gap | `{"attribute": "qualifying_exam_gap_years", "op": "lte", "value": 2}` | 4 / 11.0 | The gap period between the year of passing the qualifying examination and the session of admission in degree course should not be more than two years. | Inclusive maximum gap. | HUMAN_REVIEW_REQUIRED |
| assistance | `{"attribute": "other_financial_assistance", "op": "eq", "value": false}` | 4 / 11.0 | The grant of scholarship is subject to the condition that the student does not receive any financial assistance in shape of scholarship/any emoluments, salary, stipend etc. from any other source during her course of study in the Institute. | Broader than concurrent scholarships alone. | HUMAN_REVIEW_REQUIRED |

Application material includes state/UT income certification. Renewal requires promotion and a passing certificate or marksheet with a letter from the head of the institution. Review selection tables separately.

### AICTE Pragati Scholarship Scheme for Girl Students (Diploma) · 2020-21

Source document SHA-256: `b08078fff7f6f35f67422ebe5314e13ac2fcdaba3d3b5b5ad68f6d618eb57dd2`.

| Rule | Encoded condition | PDF page / section | Exact excerpt | Interpretation | Status |
|---|---|---|---|---|---|
| income | `{"attribute": "annual_family_income_inr", "op": "lte", "value": 800000}` | 2 / 2.0(3) | Family income from all sources should not be more than Rs. 8 lakh per annum during the current financial year. | Inclusive upper limit; income certificate reviewed separately. | HUMAN_REVIEW_REQUIRED |
| admission | `{"op": "all", "children": [{"attribute": "aicte_approved_institution", "op": "eq", "value": true}, {"attribute": "technical_course_level", "op": "eq", "value": "diploma"}, {"op": "any", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 1}, {"op": "all", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 2}, {"attribute": "lateral_entry", "op": "eq", "value": true}]}]}]}` | 2 / 2.0(1) | The girl candidate should be admitted to First year of Diploma level course OR Second year of Diploma level course through lateral entry in any of the AICTE approved Institution of respective year. | First year or second year via lateral entry, in the specified course and approved institution. | HUMAN_REVIEW_REQUIRED |
| girl-applicant | `{"attribute": "girl_applicant", "op": "eq", "value": true}` | 2 / 2.0(1) | The girl candidate should be admitted to First year of Diploma level course OR Second year of Diploma level course through lateral entry in any of the AICTE approved Institution of respective year. | Documented applicant category. | HUMAN_REVIEW_REQUIRED |
| family-cap | `{"attribute": "girl_applicants_in_family", "op": "lte", "value": 2}` | 2 / 2.0(2) | Maximum two girls child per family are eligible. | Count applicants under the scheme including the applicant; reviewer to confirm cap interpretation. | HUMAN_REVIEW_REQUIRED |
| admission-gap | `{"attribute": "qualifying_exam_gap_years", "op": "lte", "value": 2}` | 4 / 11.0 | The gap period between the year of passing the qualifying examination and the session of admission in diploma course should not be more than two years. | Inclusive maximum gap. | HUMAN_REVIEW_REQUIRED |
| assistance | `{"attribute": "other_financial_assistance", "op": "eq", "value": false}` | 4 / 11.0 | The grant of scholarship is subject to the condition that the student does not receive any financial assistance in shape of scholarship/any emoluments, salary, stipend etc. from any other source during her course of study in the Institute. | Broader than concurrent scholarships alone. | HUMAN_REVIEW_REQUIRED |

Application material includes state/UT income certification. Renewal requires promotion and a passing certificate or marksheet with a letter from the head of the institution. Review selection tables separately.

### AICTE Saksham Scholarship Scheme for Specially-Abled Student (Degree) · 2020-21

Source document SHA-256: `06ebed9e50a47ae76cba985ddde78cd65f19f2193b0e4c9c164fff529580474c`.

| Rule | Encoded condition | PDF page / section | Exact excerpt | Interpretation | Status |
|---|---|---|---|---|---|
| income | `{"attribute": "annual_family_income_inr", "op": "lte", "value": 800000}` | 2 / 2.0(3) | Family income from all sources should not be more than Rs. 8 lakh per annum during the current financial year. | Inclusive upper limit; income certificate reviewed separately. | HUMAN_REVIEW_REQUIRED |
| admission | `{"op": "all", "children": [{"attribute": "aicte_approved_institution", "op": "eq", "value": true}, {"attribute": "technical_course_level", "op": "eq", "value": "degree"}, {"op": "any", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 1}, {"op": "all", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 2}, {"attribute": "lateral_entry", "op": "eq", "value": true}]}]}]}` | 2 / 2.0(1) | The candidate should be admitted to First year of Degree level course OR Second year of Degree level course through lateral entry in any of the AICTE approved Institution of respective year. | First year or second year via lateral entry, in the specified course and approved institution. | HUMAN_REVIEW_REQUIRED |
| disability | `{"attribute": "disability_percentage", "op": "gte", "value": 40}` | 2 / 2.0(2) | Specially-abled student, having disability of not less than 40%. | Inclusive lower limit. | HUMAN_REVIEW_REQUIRED |
| admission-gap | `{"attribute": "qualifying_exam_gap_years", "op": "lte", "value": 2}` | 3 / §8.0 | The gap period between the year of passing the qualifying examination and the session of admission in degree course should not be more than two years. | Inclusive maximum gap. | HUMAN_REVIEW_REQUIRED |
| assistance | `{"attribute": "other_financial_assistance", "op": "eq", "value": false}` | 3 / §8.0 | The grant of scholarship is subject to the condition that the student does not receive any financial assistance in shape of scholarship/any emoluments, salary, stipend etc. from any other source during her/ his course of study in the Institute. | Broader than concurrent scholarships alone. | HUMAN_REVIEW_REQUIRED |

Application material includes state/UT income certification. Renewal requires promotion and a passing certificate or marksheet with a letter from the head of the institution. Review selection tables separately.

### AICTE Saksham Scholarship Scheme for Specially-Abled Student (Diploma) · 2020-21

Source document SHA-256: `8f9178c2c2a6b3dcc45dd30fd296bcf9c5e6316bbae8745a7b4323ad4b4d8b2a`.

| Rule | Encoded condition | PDF page / section | Exact excerpt | Interpretation | Status |
|---|---|---|---|---|---|
| income | `{"attribute": "annual_family_income_inr", "op": "lte", "value": 800000}` | 2 / 2.0(3) | Family income from all sources should not be more than Rs. 8 lakh per annum during the current financial year. | Inclusive upper limit; income certificate reviewed separately. | HUMAN_REVIEW_REQUIRED |
| admission | `{"op": "all", "children": [{"attribute": "aicte_approved_institution", "op": "eq", "value": true}, {"attribute": "technical_course_level", "op": "eq", "value": "diploma"}, {"op": "any", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 1}, {"op": "all", "children": [{"attribute": "admission_year_of_study", "op": "eq", "value": 2}, {"attribute": "lateral_entry", "op": "eq", "value": true}]}]}]}` | 2 / 2.0(1) | The candidate should be admitted to First year of Diploma level course OR Second year of Diploma level course through lateral entry in any of the AICTE approved Institution of respective year. | First year or second year via lateral entry, in the specified course and approved institution. | HUMAN_REVIEW_REQUIRED |
| disability | `{"attribute": "disability_percentage", "op": "gte", "value": 40}` | 2 / 2.0(2) | Specially-abled student, having disability of not less than 40%. | Inclusive lower limit. | HUMAN_REVIEW_REQUIRED |
| admission-gap | `{"attribute": "qualifying_exam_gap_years", "op": "lte", "value": 2}` | 3 / §8.0 | The gap period between the year of passing the qualifying examination and the session of admission in diploma course should not be more than two years. | Inclusive maximum gap. | HUMAN_REVIEW_REQUIRED |
| assistance | `{"attribute": "other_financial_assistance", "op": "eq", "value": false}` | 3 / §8.0 | The grant of scholarship is subject to the condition that the student does not receive any financial assistance in shape of scholarship/any emoluments, salary, stipend etc. from any other source during her/ his course of study in the Institute. | Broader than concurrent scholarships alone. | HUMAN_REVIEW_REQUIRED |

Application material includes state/UT income certification. Renewal requires promotion and a passing certificate or marksheet with a letter from the head of the institution. Review selection tables separately.

## UGC 2026–27 drafts

The final-page Special Note in each PDF explicitly describes the 2026–27 institution criteria. This anchors the version year despite the earlier edition on the cover.

### Ishan Uday Special Scholarship Scheme for North Eastern Region

Source SHA-256 `58a6175f9c5e136ab56e9346fc24497df9d50f58ce9bc47764872cb1bd887b91`. [National Scholarship Portal guidelines](https://scholarships.gov.in/public/schemeGuidelines/Guidelines_ISHAN%20UDAY_2324.pdf).

| Rule | Encoded condition | PDF page / clause | Exact excerpt | Status |
|---|---|---|---|---|
| institution | `{"attribute": "ugc_eligible_institution", "op": "eq", "value": true}` | 6 / Special Note | The eligibility criteria of HEIs as was followed in the Academic Year 2025-26 may be continued in the Academic Year 2026-27 i.e. the scholarship will be available for pursuing UG degree programme in the following types of institutions only: 1. Universities/Colleges/Institutes included under section 2(f) of UGC Act, 1956. 2. Deemed to be Universities under section 3 of the UGC Act 1956. 3. Institutions fully funded by Central or State Governments and empowered to award Degrees. 4. Institutions of National Importance. | HUMAN_REVIEW_REQUIRED |
| school | `{"attribute": "class12_ner_recognized_school", "op": "eq", "value": true}` | 2 / 2(I) | The scholarship is open to those students who have passed Class XII or equivalent examination from a school situated within NER through a recognized Board of Education including Central Board of Secondary Education (CBSE), Indian Certificate of Secondary Education (ICSE), National Institute of Open Schooling (NIOS). | HUMAN_REVIEW_REQUIRED |
| recognized-course | `{"attribute": "recognized_degree_programme", "op": "eq", "value": true}` | 2 / 2(II) | The scholarship is available for those students only, who are pursuing a recognized UG degree programmes as specified and notified by UGC from time to time. | HUMAN_REVIEW_REQUIRED |
| first-year | `{"attribute": "first_year", "op": "eq", "value": true}` | 2 / 2(III) | Only the students, who are already admitted in the first year of UG degree programme in an eligible university/college/institution within India, are eligible to apply. | HUMAN_REVIEW_REQUIRED |
| first-degree | `{"attribute": "first_degree_at_level", "op": "eq", "value": true}` | 2 / 2(IV) | The scholarship is available to the students for first UG Degree only. | HUMAN_REVIEW_REQUIRED |
| regular | `{"attribute": "regular_course", "op": "eq", "value": true}` | 3 / 2(VII) | The scholarship is available for students who are admitted in UG degree programme through ‘Regular/Full Time’ mode only. | HUMAN_REVIEW_REQUIRED |
| management | `{"attribute": "management_quota", "op": "eq", "value": false}` | 3 / 2(VIII) | Students gaining admission through ‘Management Quota’ are not eligible to apply. | HUMAN_REVIEW_REQUIRED |
| income | `{"attribute": "parental_annual_income_inr", "op": "lt", "value": 450000}` | 3 / 2(IX) | The income of the parents of the student should be below Rs. 04.50 lakh per annum. | HUMAN_REVIEW_REQUIRED |
| domicile | `{"attribute": "ner_domicile_certificate", "op": "eq", "value": true}` | 3 / 2(X) | Student should have a valid Domicile Certificate of any State of NER. | HUMAN_REVIEW_REQUIRED |
| disclosure | `{"op": "when", "children": [{"op": "eq", "attribute": "other_scholarship", "value": true}, {"op": "eq", "attribute": "other_scholarship_declared", "value": true}]}` | 3 / 4 | In case, a candidate is already in receipt of any scholarship/fellowship, he/she is still eligible to apply under these schemes subject to the condition that it is declared in his/her application. | HUMAN_REVIEW_REQUIRED |

### National Scholarship for Postgraduate Studies

Source SHA-256 `f27d78ed021e88d910ae2aca039092aacf9e054769e8140f8e8a4b39ec206a47`. [National Scholarship Portal guidelines](https://scholarships.gov.in/public/schemeGuidelines/Guidelines_NATIONAL_SCHOLARSHIP_FOR_POSTGRADUATE_STUDIES_UGC_2324.pdf).

| Rule | Encoded condition | PDF page / clause | Exact excerpt | Status |
|---|---|---|---|---|
| institution | `{"attribute": "ugc_eligible_institution", "op": "eq", "value": true}` | 8 / Special Note | The eligibility criteria of HEIs as was followed in the Academic Year 2025-26 may be continued in the Academic Year 2026-27 i.e. the scholarships under this scheme shall be available for pursuing PG degree programme in the following types of institutions only:: 1. Universities/Colleges/Institutions included under Section 2(f) of UGC Act, 1956. 2. Deemed to be Universities under Section 3 of the UGC Act 1956.. 3. Institutions fully funded by Central or State Governments and empowered to award Degrees. 4. Institutions of National Importance. | HUMAN_REVIEW_REQUIRED |
| prior-ug | `{"attribute": "recognized_undergraduate_degree", "op": "eq", "value": true}` | 2 / Introduction | The scholarship is open to those students who have acquired a recognized Undergraduate Degree from an Institution which is recognized under Section 2(f) or Section 3 of UGC Act, 1956 or is authorized to award specified degrees as per section 22(1) of the UGC Act. | HUMAN_REVIEW_REQUIRED |
| first-degree | `{"attribute": "first_degree_at_level", "op": "eq", "value": true}` | 2 / 2(i)(1) | The scholarship is available to the students for the first PG Degree programme only. | HUMAN_REVIEW_REQUIRED |
| first-year | `{"attribute": "first_year", "op": "eq", "value": true}` | 2 / 2(i)(2) | Only the students, who are already admitted in the first year of PG degree programme in an eligible university/college/institution, (hereinafter referred to as the ‘Institution’), are eligible to apply. | HUMAN_REVIEW_REQUIRED |
| age | `{"attribute": "age_at_admission_years", "op": "lt", "value": 30}` | 2 / 2(i)(4) | Only students who are below the age of 30 years of age as on the date of admission in the first semester/year of a PG programme are eligible to apply under these schemes. | HUMAN_REVIEW_REQUIRED |
| regular | `{"attribute": "regular_course", "op": "eq", "value": true}` | 3 / 2(i)(5) | The scholarship is available only for students who are admitted to PG degree programme through ‘Regular/Full Time’ mode. | HUMAN_REVIEW_REQUIRED |
| recognized-course | `{"attribute": "recognized_degree_programme", "op": "eq", "value": true}` | 3 / 2(i)(6) | The scholarship is available only for students who are pursuing recognized PG degree programmes leading to specified PG degrees notified by UGC from time to time i.e. the nomenclature and duration of course should be as per UGC Notification on Specification of Degrees, 2014, as amended from time to time. | HUMAN_REVIEW_REQUIRED |
| disclosure | `{"op": "when", "children": [{"op": "eq", "attribute": "other_scholarship", "value": true}, {"op": "eq", "attribute": "other_scholarship_declared", "value": true}]}` | 4 / 2(iii)(iii) | In case a student is already in receipt of any scholarship/fellowship, he/she is still eligible to apply under the scheme subject to the condition that it is declared in his/her application. | HUMAN_REVIEW_REQUIRED |

## Remaining source worksheets

| Document | Source clauses and candidate interpretation | Blocker |
|---|---|---|
| AICTE Swanath, May 2025 | PDF p. 2, §2. Qualifying family circumstance, annual family income at or below ₹800,000, regular degree or diploma at an approved institution and course, and no Central, State or AICTE-sponsored scholarship. PDF pp. 6–8 should be checked for renewal and category evidence. | Both aliases have identical bytes. Cover names a publication month without an explicit academic year. Confirm any category ambiguity and review the sparse p. 5. |
| MHA PMSS, revised 2026–27 | Visual review, PDF pp. 2–8. CAPF/Assam Rifles and State/UT police categories are separate. Minimum entry-qualification marks are 60% for fresh cases and renewal marks are at least 50%. The two-child cap, lateral-entry Diploma exception, course recognition and exclusions require conditional rules. The scheme is merit-based and the guide permits a separate welfare award. Verify category-dependent documents and one-year renewal grace period. | Scan has no usable text layer. Confirm the full appendix, transcribe clauses and validate the category table and documents before importing executable rules. |

## Existing 2025–26 drafts

The [NSP staging copy of the May 2025 Swanath guidelines](https://uat.nsp.gov.in/public/schemeGuidelines/AICTE/AICTE_3038_G.pdf#page=1)
and the [AICTE 2026–27 application notice hosted by Thapar Institute](https://www1.thapar.edu/upload/files/NOTICE-AICTE%20PRAGATI%2C%20SAKSHAM%20%26%20SWANATH%20%202026-27.pdf#page=1)
establish the guideline edition and a later application cycle separately. A
reviewer should obtain any later AICTE clarification on concurrent funding
before assigning the May 2025 conditions to the 2026–27 version.

The supplied files do not replace either PM-USP draft. Original evidence and version identifiers are preserved. The Ministry of Education [SSSJKL FAQ Q15](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/PM-USP-FAQs.pdf#page=3) and [AICTE registration instructions](https://www.education.gov.in/sites/upload_files/mhrd/files/upload_document/PM-USP-InstructionManual.pdf#page=3) confirm that a lateral engineering route exists. An earlier vacancy year can be intentional, but the original governing notice is needed to confirm diploma cohorts, conditions and seat availability. The rule remains unresolved.

## Independent approval checklist

1. Match each archive digest to an authenticated publisher copy. Confirm the edition, date, physical and printed page references, and completeness of the rule mapping.
2. Compare each excerpt with its page and review boundary semantics, exceptions, documentary requirements and selection limits. Record reviewer notes and resolve open questions.
3. Reject a candidate by leaving it in DRAFT and documenting the reason. Correct a draft using `PUT /api/admin/policy-versions/{id}`. Preserve published versions and submit corrections as new versions.
4. As a policy administrator, submit via `POST /api/admin/policy-versions/{id}/submit-review`. An independent human administrator must then use `POST /api/admin/policy-versions/{id}/verify` with `{"reviewed":true,"notes":"Record the reviewer’s evidence and applicability checks here"}`. Unresolved rules block submission.
