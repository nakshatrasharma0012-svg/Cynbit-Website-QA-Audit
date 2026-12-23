# Cynbit Website Quality Audit — Final QA Audit Report

**Project Name:** Cynbit Website Quality Audit  
**Assessment:** QA Testing Intern Practical Assessment (Cynbit Technologies)  
**Candidate:** Nakshatra Sharma  
**Target Website:** https://cynbit.in/  
**Audit Date:** 2026-12-23  
**Status:** Complete (Phases 1–4 + Candidate Manual Observations Integrated)

---

## 1. Executive Summary & Release-Quality Assessment

A low-volume, non-destructive quality audit was executed against the live public website **https://cynbit.in/** using **Python 3.12.10**, **Pytest 9.2.0**, and **Playwright 1.66.1** driving local **Google Chrome 159.0.8154.112** and **Microsoft Edge 159.0.4402.78**, supplemented by the candidate's manual Lighthouse observations from **December 23, 2026** and targeted offline/320px verification checks.

**Overall Release-Quality Assessment: Ready for Public Marketing Use with Targeted Accessibility, Small-Viewport Responsive, Error-Handling & Hardening Improvements.**
- **Availability & Runtime Stability (Strong):** All 5 core pages (`/`, `/services`, `/careers`, `/bitelevate`, `/contact`) and 5 secondary pages (`/products`, `/blog`, `/story`, `/privacy`, `/terms`) returned **HTTP 200** with **0 Chrome console errors**, **0 uncaught JS errors**, and **0 genuinely broken images** after lazy-loading retest.
- **Responsive Layout (Strong at ≥360px; Defect at 320×568):** **0/20** horizontal overflow failures at `360×800`, `390×844`, `768×1024`, and `1440×900`. However, a fresh online check at **`320×568`** confirmed that the fixed bottom navigation bar **clips the `CONTACT` tab right off the right edge** (`"CON"`, `scrollWidth: 373px` inside `320px`; `BUG-008`).
- **Accessibility & HTML Semantics (Needs Remediation):** 7 confirmed issues (`BUG-001`–`BUG-007`), including unlabelled Contact form controls, nested `<main>` landmarks, `<a><button>` nested interactives (live duplicate keyboard Tab stops), missing dropdown ARIA/`Enter` support, duplicate `<title>` brand suffixes, minor Contact hero typo, and skipped heading levels (`h2→h4`).
- **Offline Form Failure UX (Needs Improvement):** On offline submission, the Contact button transitions to `"ARCHITECTING CONNECTION..."` (`disabled=true`) with **no inline error alert** while `POST /contact` fails (`BUG-009`).
- **Passive Security Hygiene (Hardening Opportunity):** HTTP→HTTPS redirect works and mixed content is `0`. Standard HTTP response security headers are absent and server banners are exposed; logged strictly as **hardening recommendations**, not confirmed exploitable vulnerabilities.

---

## 2. Scope, Safety Boundaries & Limitations

### In Scope
- Core public routes: `/`, `/services`, `/careers`, `/bitelevate`, `/contact`
- Secondary routes reached via visible links: `/products`, `/blog`, `/story`, `/privacy`, `/terms`
- Availability, metadata, navigation, dropdowns, mobile menu, contact form client-side validation & offline failure handling, Careers/BitElevate CTA inspection
- Lazy-image retest with incremental scrolling and bounded decode waits
- Responsive matrix across `320×568` (Contact), `360×800`, `390×844`, `768×1024`, and `1440×900`
- Keyboard navigation (`Tab`, `Shift+Tab`, `Enter`, `Escape`), focus indicators, heading hierarchy, ARIA/labels
- Cross-browser smoke tests on Chrome and Microsoft Edge
- Laboratory Playwright timings + candidate's manual Lighthouse observations (2026-12-23)
- Passive security observation of HTTPS redirect, response headers, mixed content, legal links, and ordinary form attributes

### Safety Boundaries
- **Zero real submissions** (contact enquiries, job applications, enrollments, newsletter sign-ups, or Cashfree payments).
- A Playwright route interceptor aborted mutating `POST`/`PUT`/`PATCH`/`DELETE` requests to `cynbit.in` and form/payment endpoints.
- No penetration testing, vulnerability exploitation, authentication bypass, hidden endpoint discovery, fuzzing, or load testing was performed.

### Explicit Limitations
- **Safari / iOS / Physical Mobile Devices / Firefox:** Not tested (unavailable on Windows host).
- **Automated Lighthouse CLI & `axe-core`:** Not installed locally; manual Chrome Lighthouse runs were contributed by the candidate (disclosures below).
- **Color Contrast Sampler:** Automated JS contrast check inspects solid ancestor `backgroundColor` only; white text on gradient cards (`BitElevate.`, `EXPLORE PROGRAM`, `Practical specialization tracks`) evaluated against a light fallback background (`1.05:1`) and is **not** logged as a confirmed bug.
- **Live E2E Submissions (`TC-25`, `TC-31`, `TC-33`):** Prohibited on live third-party site; require a staging environment.

---

## 3. Test Environment Matrix

| Component | Details |
|---|---|
| Operating System | Windows |
| Python | `3.12.10` (`.venv`) |
| Test Framework | `pytest 9.2.0` |
| Browser Automation | `playwright 1.66.1` |
| Primary Browser | Google Chrome `159.0.8154.112` (`channel="chrome"`, headless) |
| Secondary Browser | Microsoft Edge `159.0.4402.78` (`channel="msedge"`, headless) |
| Viewports Tested | `320×568` (Contact), `360×800`, `390×844`, `768×1024`, `1440×900` |
| Target URL | `https://cynbit.in/` |
| Unavailable Environments | Firefox, Safari, Physical Mobile Devices, automated Node/Lighthouse CLI |

---

## 4. Test Execution Summary (Automated vs. Manual Matrix)

### A. Automated Pytest Suite (56 collected checks — preserved unchanged)

| Run | Collected | Passed | Failed | Skipped (Safety) | Duration | Artifact |
|---|---:|---:|---:|---:|---:|---|
| Phase 2 Baseline | 56 | 43 | 10 *(5 real + 5 pre-scroll lazy images)* | 3 | `154.01s` | `reports/phase2_baseline/pytest_output.txt` |
| **Phase 4 Final Regression** | **56** | **48** | **5** (all confirmed a11y/HTML bugs) | **3** | `173.26s` | `reports/pytest_output_final.txt` |

### B. Planned Test-Case Matrix (`test_cases/test_case_matrix.csv` — 47 cases)
- **Pass:** 35 *(includes `TC-47` manual preliminary Lighthouse observations)*
- **Fail:** 8 (`TC-09`, `TC-22`, `TC-26`, `TC-27`, `TC-28`, `TC-39`, `TC-45`, `TC-46`)
- **Not Run / Unavailable / Safety Boundary:** 4 (`TC-25`, `TC-31`, `TC-33`, `TC-41`)

---

## 5. Deep-Audit & Phase 5 Targeted Verification Results

### 5.1 Lazy-Image Retest (`TC-35` → Pass)
- `/` (Home): **12/12** loaded, `0` HTTP errors
- `/services`: **7/7** loaded, `0` HTTP errors
- `/careers`: **7/7** loaded, `0` HTTP errors
- `/bitelevate`: **32** loaded, **3** partial decode (all `naturalWidth > 0`), `0` HTTP errors
- `/contact`: **7/7** loaded, `0` HTTP errors
- **Result:** **0 genuinely broken images.**

### 5.2 Responsive Testing (`360–1440px` + Fresh `320×568` Contact Check)
- **Standard Matrix (`360×800`, `390×844`, `768×1024`, `1440×900`):** `0/20` horizontal overflow failures (`phase3_360_contact.png`, `phase3_768_home.png`, `phase3_1440_contact_form_scrolled.png`).
- **Narrow Mobile `320×568` (Contact, fresh online load — `TC-45` Fail / `BUG-008`):**
  - Page `documentElement.scrollWidth` = `320px` (no full-page scrollbar), **however** the fixed bottom `<nav>` has `scrollWidth: 373px` inside a `320px` viewport, **visually clipping the active `CONTACT` tab to `"CON"`** (`right: 373px`).
  - Content blocks (`"The Blueprint."`, `"MAIL US AT:"`, email links) extend to `right: 334px`, and `"READY TO CONSTRUCT?"` has `scrollWidth: 231px > clientWidth: 190px`.
  - Evidence: `screenshots/phase5_320_contact.png`, `screenshots/phase5_320_contact_form.png`, `reports/phase5_verification.json`.

### 5.3 Contact Form Offline / Network-Failure Recovery (`TC-46` → `BUG-009`)
- Synthetic test data (`"QA Test User"`, `"qa-offline-test@example.invalid"`) submitted with browser context switched **offline** and mutating network requests aborted by safety guard (zero real enquiry transmitted).
- **Observed behavior:** `POST https://cynbit.in/contact` was attempted and aborted (`net::ERR_INTERNET_DISCONNECTED` / safety guard). The submit button immediately changed from `"SEND INQUIRY"` (`disabled=false`) to **`"ARCHITECTING CONNECTION..."` (`disabled=true`)** at **`+0.51s`** and remained in that state at **`+2.03s`** with **no visible inline error message or alert** (`alerts=[]`, `err_in_form=false`).
- **Caveat:** Around **`+5s`**, the site's timed newsletter modal (`"THE ARCHITECT'S DIGEST."`) opened over the Contact form, preventing clean automated reads of the Contact button at `+5s` and `+10s`. The candidate's manual observation that the button can remain stuck in loading state aligns with the verified absence of immediate offline error recovery UI.
- **Expected behavior:** Catch rejected `fetch`/network errors (or add a timeout), re-enable the button immediately, preserve user input, and display a clear inline error + retry option.
- **Evidence:** `reports/phase5_verification.json`, `screenshots/phase5_contact_offline_submit.png`.

### 5.4 Keyboard & Accessibility Review
- `10/10` Tab stops on `/` show visible focus indicators.
- Confirmed duplicate keyboard focus stop on `"Start discovery"` (`<a>` #9 + nested `<button>` #10 — `BUG-003`).
- Desktop dropdown `COMPANY` does **not** open with `Enter` (`BUG-005`).
- Skipped heading levels (`h2 → h4`) on all 5 core pages (`BUG-007`).

### 5.5 Cross-Browser Compatibility
- **Google Chrome `159.0.8154.112`:** All 5 core pages HTTP `200`, `0` console errors, `0` overflow (`≥360px`).
- **Microsoft Edge `159.0.4402.78`:** All 5 core pages HTTP `200`, `0` overflow (`1440×900`). Console logged `net::ERR_BLOCKED_BY_CLIENT.Inspector` on `/services` (3) and `/careers` (2) caused by the audit's own safety guard aborting non-GET requests — **not** site defects.
- **Firefox / Safari / Physical Mobile:** Not tested (unavailable).

---

## 6. Performance Measurements (Preliminary Laboratory Only)

### A. Playwright Navigation & Paint Metrics (Chrome `159.0.8154.112`, Desktop `1440×900`, unthrottled)
| Page | TTFB (ms) | FCP (ms) | DCL (ms) | Load Event (ms) | Transfer (KB) | Resources |
|---|---:|---:|---:|---:|---:|---:|
| `/` (Home) | 1846 | 4984 | 4222 | 10278 | 370 | 46 |
| `/services` | 276 | 1976 | 1614 | 4443 | 369 | 49 |
| `/careers` | 1448 | 3192 | 3280 | 6496 | 373 | 44 |
| `/bitelevate` | 606 | 2556 | 1267 | 2992 | 324 | 25 |
| `/contact` | 265 | 2920 | 2479 | 4056 | 302 | 33 |

### B. Candidate Manual Chrome Lighthouse Observations (December 23, 2026)

> **Important Disclosure:** Both runs below are **preliminary laboratory measurements**, **not** production or field Core Web Vitals (CrUX).
> - **Run 1** experienced **browser-extension interference** and a **cache-clearing timeout**. Extension-injected scripts and errors are **not** attributed to Cynbit.
> - **Run 2** improved after re-testing, but its **clean-profile status is unverified**.

| Metric | Manual Lighthouse Run 1 | Manual Lighthouse Run 2 |
|---|---:|---:|
| **Performance** | `28` | `36` |
| **Accessibility** | `82` | `86` |
| **Best Practices** | `96` | `73` |
| **SEO** | `100` | `100` |
| **FCP** | `3.7 s` | `1.4 s` |
| **LCP** | `12.9 s` | `3.9 s` |
| **TBT** | `6480 ms` | `1330 ms` |
| **Speed Index** | `12.3 s` | `4.9 s` |
| **CLS** | `0` | `0` |

---

## 7. Passive Security Observations (Hardening Recommendations Only)
- **HTTP → HTTPS redirect:** Passes (`http://cynbit.in/` → `https://cynbit.in/`).
- **Mixed content:** `0` insecure `http://` assets.
- **Legal links:** `/privacy` and `/terms` present and HTTP `200`.
- **Standard response headers absent (hardening opportunity, not confirmed exploitable vulnerabilities):** `Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`.
- **Server banners exposed:** `server: nginx/1.24.0 (Ubuntu)`, `x-powered-by: Next.js`.

---

## 8. Error Classification & Non-Bug Separation
- **Expected offline network errors** (`net::ERR_INTERNET_DISCONNECTED` on avatars/resources when context is offline) — **not** website defects.
- **Potential browser-extension runtime errors / scripts** (observed during manual Lighthouse Run 1) — **not** attributed to Cynbit.
- **Safety-guard-aborted requests** (`net::ERR_BLOCKED_BY_CLIENT.Inspector` on Edge & analytics POSTs) — caused by audit tooling, **not** website defects.

---

## 9. AI-Assisted Testing Disclosure
This audit used AI-assisted Playwright scripting and report drafting (Antigravity) directed and reviewed by candidate **Nakshatra Sharma**. All automated test results, screenshots, timings, and DOM findings were captured live from `https://cynbit.in/`. Manual Lighthouse scores (Run 1 & Run 2) were provided by the candidate from December 23, 2026 runs and are disclosed as preliminary laboratory measurements. All original Phase 2 and Phase 4 automated results are preserved untouched.
