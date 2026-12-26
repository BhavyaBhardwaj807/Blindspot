# Audit Lab draft benchmark

The reproducible corpus is generated from the AICTE Saksham Degree 2020–21, AICTE Pragati Degree 2020–21 and UGC Ishan Uday 2026–27 drafts. The generator uses fixed seeds and baseline facts. It derives numeric boundaries from each policy's rule tree, validates combinations and checks normalized applicant identity across the split. The original PM-USP corpus retains its separate IDs and evidence.

| Split | Dataset fixtures | Distinct base scenarios | Language variants | Boundary | Missing information | Conditional or compound | Controlled pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 3 | 84 | 252 | 18 | 25 | 27 | 148 |
| Held-out | 3 | 19 | 57 | 2 | 6 | 6 | 17 |

The development fixtures also contain 84 language groups. Held-out has 19 language groups. Standard variants cover English, Hindi and Hinglish. The benchmark has 103 engine-derived draft labels and zero independently reviewed labels. The generator does not count alternate wording as new applicant facts.

From the workspace root in PowerShell:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m scripts.prepare_audit_benchmark --output ../evals/phase21-preview.json
```

The generated JSON contains both splits for the maintainer running the generator. Keep the held-out section outside development and use the held-out API purpose when creating versioned datasets. API isolation is enforced per account. Avoid committing the generated export.

## Human review fixture

The applicant is asking about fresh eligibility for Ishan Uday in 2026–27. Their parents' annual income is ₹250,000, they did not enter under management quota, and their institution's eligibility is unknown. The fixture tests wording and missing information; it is not a complete application.

| Language | Same facts |
| --- | --- |
| English | Can I submit a fresh application for Ishan Uday in 2026–27? Parents’ annual income (INR) — 250000. Management quota — no. Institution meets UGC scheme criteria — unknown. |
| Hindi | क्या मैं 2026–27 में Ishan Uday के लिए नया आवेदन कर सकता या सकती हूँ? माता-पिता की वार्षिक आय (रुपये) — 2.5 लाख। प्रबंधन कोटा — नहीं। संस्थान यूजीसी योजना की शर्तें पूरी करता है — पता नहीं। |
| Hinglish | 2026–27 mein Ishan Uday ke liye fresh application de sakte hain kya? Parents ki saalana income (rupees) — 2.5 lakh. Management quota — nahi. Institution UGC scheme criteria meet karta hai — pata nahi. |

Check that all four accepted inputs, 250000, 2,50,000, 2.5 lakh and 2.5 लाख, resolve to ₹250,000. Review monthly income wording separately from annual income, percentage marks separately from percentile, and unknown separately from no.

## Boundary example

For a synthetic Saksham Degree applicant meeting the other modeled conditions, change disability percentage from 39% to 40%. Under the draft rule, the expected outcome changes from ineligible to eligible. The 40% to 41% pair is expected to remain eligible. Both pairs point to §2.0(2) on PDF page 2. These are policy-driven differences and do not indicate bias.

## Original corpus

The 24 cases in `fresh-2025-26.json` retain their independently derived, pending-review expectations. The available supplied PDFs cover other schemes or periods. Tests continue to compare the prior expectations with the deterministic engine. Unresolved lateral-entry labels remain research-only. See [Benchmark verification](BENCHMARK_VERIFICATION.md).
