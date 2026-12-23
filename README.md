# Cynbit Website Quality Audit

**Project:** Cynbit Website Quality Audit (QA Testing Intern Practical Assessment)  
**Candidate:** Nakshatra Sharma  
**Target Website:** https://cynbit.in/  
**Status:** Complete (Phases 1–4 + Manual Observations Integrated, Ready for Review)

## Key Deliverables

- **QA Audit Report:** [reports/QA_Audit_Report.md](reports/QA_Audit_Report.md) ([PDF](reports/QA_Audit_Report.pdf))
- **Structured Bug & Issue Report (`BUG-001`–`BUG-009`):** [reports/Bug_and_Issue_Report.md](reports/Bug_and_Issue_Report.md) ([PDF](reports/Bug_and_Issue_Report.pdf))
- **Prioritized Improvement Recommendations:** [reports/Improvement_Recommendations.md](reports/Improvement_Recommendations.md) ([PDF](reports/Improvement_Recommendations.pdf))
- **Planned Test-Case Matrix (47 cases):** [test_cases/test_case_matrix.csv](test_cases/test_case_matrix.csv)

## Summary of Results

- **Final Automated Pytest Suite:** `56` checks — **48 passed**, **5 failed** (all confirmed structural/a11y bugs), **3 skipped** (safety boundary)
- **Phase 2 Baseline (Preserved):** `reports/phase2_baseline/` (`43 passed, 10 failed, 3 skipped`)
- **Confirmed Bugs (`BUG-001`–`BUG-009`):** Unlabelled Contact form controls, nested `<main>` landmarks, `<a><button>` nested interactives (duplicate Tab stops), duplicate `<title>` suffix, missing dropdown ARIA/`Enter` support, minor Contact hero typo, skipped heading levels (`h2→h4`), **`320×568` bottom nav clipping (`"CON"`)**, and **Contact form offline failure state lacking error recovery UI**.
- **Manual Lighthouse Observations (2026-12-23, preliminary lab only):** Run 1 (`Perf 28 / A11y 82 / BP 96 / SEO 100`, extension interference & cache-clearing timeout); Run 2 (`Perf 36 / A11y 86 / BP 73 / SEO 100`, clean-profile unverified).
- **Media & Responsive:** `0` genuinely broken images; `0/20` overflow failures across `360×800`–`1440×900`; `1` confirmed clipping defect at `320×568`.
- **Cross-Browser:** Tested on **Chrome `159.0.8154.112`** and **Edge `159.0.4402.78`** (Firefox/Safari/physical mobile unavailable).

## Project Structure

- `tests/` — Playwright + Pytest automation suite
- `test_cases/` — Planned test-case matrix (`test_case_matrix.csv`)
- `reports/` — Markdown + PDF deliverables, raw JSON/XML evidence, and `phase2_baseline/`
- `screenshots/` — Sanitized desktop, tablet, mobile (`320px`/`360px`/`390px`), keyboard, offline, and Edge evidence PNGs
- `performance_results/` — Laboratory Playwright timing metrics (CSV/JSON)
- `console_logs/` — Browser console and network logs

## Running Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

## Safety, Privacy & AI-Assisted Testing Disclosure

- **Safety & Privacy:** Low-volume, non-destructive testing only. Mutating `POST`/`PUT`/`PATCH`/`DELETE` requests are aborted by a Playwright safety guard. Zero real submissions were transmitted. No credentials, personal candidate emails, or unrelated browser data are stored in this repository.
- **AI-Assisted Testing Disclosure:** Automation scripting, evidence parsing, and report drafting were assisted by AI (Antigravity) under the direction and review of candidate **Nakshatra Sharma**. All automated test runs, DOM checks, screenshots, and timing metrics were executed live against `https://cynbit.in/`, and manual Lighthouse runs (December 23, 2026) are explicitly disclosed as preliminary laboratory measurements with noted limitations.
