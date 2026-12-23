# Cynbit Website Quality Audit — Final Bug & Issue Report

**Target Website:** https://cynbit.in/  
**Audit Date:** 2026-12-23  
**Browser / Environment:** Google Chrome `159.0.8154.112` & Microsoft Edge `159.0.4402.78` via Playwright `1.66.1` (Windows, Python `3.12.10`)  
**Scope Note:** Confirmed website defects (`BUG-001`–`BUG-009`) are strictly separated from passive security hardening recommendations, expected offline errors, safety-guard errors, and browser-extension interference.

---

### BUG-001 — Contact Form Controls Lack Programmatically Associated Labels
- **ID:** BUG-001 | **Severity / Priority:** Medium / P1 | **Category:** Structural Accessibility (WCAG 1.3.1, 3.3.2, 4.1.2)
- **URL:** `https://cynbit.in/contact` | **Viewport:** Desktop `1440×900` (structural across all viewports)
- **Preconditions:** Open `/contact` and scroll to the inquiry form.
- **Steps:** Inspect all 5 `<input>`/`<textarea>` controls (`fullName`, `email`, `company`, `industry`, `message`) for `<label for>`, enclosing `<label>`, `aria-label`, or `aria-labelledby`.
- **Expected:** Each control has a unique `id` paired with `<label htmlFor="...">`.
- **Actual:** All 5 controls have `id=""` and no programmatic label association.
- **Evidence:** `reports/raw_audit_data.json`, `screenshots/phase3_1440_contact_form_scrolled.png`, Pytest `test_verify_contact_unlabelled_form_controls`.
- **Impact:** Screen-reader users lack properly associated field names; clicking labels does not focus inputs.
- **Fix:** Add unique `id` attributes, `<label htmlFor="...">`, and `autoComplete` hints.
- **Reproducibility:** 100%.

---

### BUG-002 — Nested `<main>` Landmarks on 5 Public Pages
- **ID:** BUG-002 | **Severity / Priority:** Low–Medium / P2 | **Category:** Structural Accessibility (ARIA Landmarks)
- **URL:** `/contact`, `/bitelevate`, `/blog`, `/privacy`, `/terms`
- **Steps:** Inspect `document.querySelectorAll('main')` and check descendant nesting.
- **Expected:** Exactly 1 top-level `<main>` landmark per page.
- **Actual:** 2 `<main>` elements per page with 1 nested inside the other (`mainCount=2`, `nestedMainCount=1`).
- **Evidence:** `reports/raw_audit_data.json`, Pytest `test_verify_nested_main_landmarks_all_core_pages`.
- **Impact:** Duplicate nested main landmarks degrade screen-reader navigation.
- **Fix:** Keep one `<main>` in `app/layout.tsx`; convert inner page `<main>` tags to `<div>` or `<section>`.
- **Reproducibility:** 100%.

---

### BUG-003 — Nested Interactive Elements (`<a>` Containing `<button>`) Causing Duplicate Tab Stops
- **ID:** BUG-003 | **Severity / Priority:** Medium / P1 | **Category:** HTML Validity & Keyboard Accessibility
- **URL:** `/contact` (4), `/careers` (22), `/products` (8), `/blog` (6), `/` (5), `/story` (2), `/bitelevate` (1), `/privacy` (1), `/terms` (1)
- **Steps:** Press `Tab` repeatedly across `"Start discovery"` on `/`; inspect `<a>` wrapping `<button>` on `/contact`.
- **Expected:** Navigation CTAs use one styled `<a>`/`<Link>` with 1 keyboard Tab stop.
- **Actual:** 50 nested `<a><button>` patterns across 9 pages. Tab stops **#9 (`<a>`) and #10 (`<button>`)** both focus `"Start discovery"`.
- **Evidence:** `reports/raw_audit_data.json`, `reports/phase3_tail_evidence.json`, `screenshots/desktop_contact_form.png`, Pytest `test_verify_nested_anchor_buttons_all_core_pages`.
- **Impact:** Redundant Tab stops for keyboard users; conflicting link+button announcements for screen readers.
- **Fix:** Style `<Link>`/`<a>` directly with button classes (or `asChild`).
- **Reproducibility:** 100%.

---

### BUG-004 — Duplicate Brand Suffix in Page `<title>` Tags
- **ID:** BUG-004 | **Severity / Priority:** Low / P2 | **Category:** User-Visible SEO / Metadata
- **URL:** `/`, `/careers`, `/contact`, `/blog`, `/privacy`, `/terms`
- **Steps:** Inspect `document.title` or browser tab text on any affected route.
- **Expected:** Single suffix (`Careers | Cynbit Technologies`).
- **Actual:** Double suffix (`| Cynbit Technologies | Cynbit Technologies`) on 6 of 10 inspected pages.
- **Evidence:** `reports/raw_audit_data.json`.
- **Impact:** Cluttered browser tabs, bookmarks, and SERP snippets.
- **Fix:** Keep `title.template` in `app/layout.tsx` and strip trailing brand suffix from route titles.
- **Reproducibility:** 100%.

---

### BUG-005 — Header Dropdowns & Mobile Menu Lack ARIA State/Label and `Enter` Support
- **ID:** BUG-005 | **Severity / Priority:** Medium / P2 | **Category:** Accessibility & Keyboard Interaction
- **URL:** `https://cynbit.in/` (global header)
- **Steps:** Inspect `COMPANY`, `EXPERTISE`, `BITELEVATE` triggers; focus `COMPANY` and press `Enter`; inspect mobile hamburger button at `390×844`.
- **Expected:** `aria-haspopup="menu"`, dynamic `aria-expanded`, opens on `Enter`/`Space`, closes on `Escape`, mobile button has `aria-label`.
- **Actual:** Desktop triggers omit `aria-haspopup`/`aria-expanded` and `Enter` did not open `COMPANY` (`dropdown_enter_opens=false`). Mobile toggle has `aria-label=""`, `aria-expanded=null`, raw ligature text `"menu"`.
- **Evidence:** `reports/raw_audit_data.json`, `reports/phase3_tail_evidence.json`, `screenshots/desktop_home_nav_interaction.png`, `screenshots/mobile_home_menu_open.png`.
- **Impact:** Keyboard and screen-reader users cannot reliably open/track navigation menus.
- **Fix:** Add keyboard handlers + ARIA state attributes; hide icon ligatures with `aria-hidden="true"`.
- **Reproducibility:** 100%.

---

### BUG-006 — Minor Copy Capitalization Error on Contact Hero Section
- **ID:** BUG-006 | **Severity / Priority:** Low / P3 | **Category:** User-Visible Copywriting
- **URL:** `https://cynbit.in/contact`
- **Steps:** Read the hero subtitle below `"Start Your Next Project With Us"`.
- **Expected:** `"...or scaling digitally, our architects are ready..."`
- **Actual:** `"...or scaling digitally, Our architects are ready..."`
- **Evidence:** `screenshots/desktop_contact_form.png`, `screenshots/phase5_320_contact.png`.
- **Impact:** Minor brand polish issue.
- **Fix:** Lowercase `"Our"` to `"our"`.
- **Reproducibility:** 100%.

---

### BUG-007 — Skipped Heading Levels (`h2 → h4`) Across Core Pages
- **ID:** BUG-007 | **Severity / Priority:** Low / P3 | **Category:** Structural Accessibility (Heading Hierarchy)
- **URL:** `/` (4), `/services` (1), `/careers` (2), `/bitelevate` (5), `/contact` (2)
- **Steps:** Extract `h1`–`h6` tags in DOM order and inspect level transitions.
- **Expected:** Sequential levels (`h1 → h2 → h3 → h4`).
- **Actual:** Multiple `h2 → h4` skips across all 5 core pages.
- **Evidence:** `reports/phase3_tail_evidence.json`, `reports/phase3_output.txt`.
- **Impact:** Minor outline navigation gap for screen readers.
- **Fix:** Use `<h3>` semantically while preserving visual sizing with CSS.
- **Reproducibility:** 100%.

---

### BUG-008 — Fixed Bottom Navigation Clips `CONTACT` Tab at `320×568`
- **ID:** BUG-008 | **Severity / Priority:** Medium / P2 | **Category:** User-Visible Responsive Defect
- **URL:** `https://cynbit.in/contact`
- **Browser & Viewport:** Google Chrome `159.0.8154.112`, Mobile **`320×568`** (fresh online load)
- **Preconditions:** Open `/contact` at `320×568`.
- **Steps:**
  1. Load `https://cynbit.in/contact` at `320×568`.
  2. Observe the fixed bottom navigation bar and right-aligned contact sections.
- **Expected:** All 5 bottom navigation tabs (`HOME`, `SERVICES`, `PRODUCTS`, `BITELEVATE`, `CONTACT`) and content paragraphs fit cleanly inside `320px`.
- **Actual:** Fixed bottom `<nav>` has `scrollWidth: 373px` inside a `320px` viewport, **visually clipping the active `CONTACT` tab to `"CON"`** (`right: 373px`). Some headings/paragraphs (`"The Blueprint."`, `"MAIL US AT:"`) extend to `right: 334px`, and `"READY TO CONSTRUCT?"` has `scrollWidth: 231px > clientWidth: 190px`.
- **Evidence:** `screenshots/phase5_320_contact.png`, `screenshots/phase5_320_contact_form.png`, `reports/phase5_verification.json`.
- **Impact:** Users on narrow `320px` phones cannot see or cleanly read the active `CONTACT` tab label.
- **Fix:** Reduce bottom-nav horizontal padding/font-size or switch to compact icons/labels below `360px` (`max-[360px]:`), and verify container padding removes the `334px` right-edge overhang.
- **Reproducibility:** 100% on fresh online load at `320×568`.

---

### BUG-009 — Contact Form Shows No Inline Error Recovery UI When Offline / Request Fails
- **ID:** BUG-009 | **Severity / Priority:** Medium / P2 | **Category:** Error Handling & Offline Recovery UX
- **URL:** `https://cynbit.in/contact`
- **Browser & Viewport:** Google Chrome `159.0.8154.112`, Desktop `1440×900`
- **Preconditions:** Fill Contact form with synthetic inputs (`"QA Test User"`, `"qa-offline-test@example.invalid"`), switch browser context **offline**, and block mutating requests (no real enquiry sent).
- **Steps:**
  1. Fill all required fields with synthetic data.
  2. Set browser context offline.
  3. Click `SEND INQUIRY`.
  4. Observe button state and error messaging over the next several seconds.
- **Expected:** On rejected `fetch` / offline state, re-enable the submit button promptly, keep user input intact, and show a clear inline error message with retry option.
- **Actual:** `POST https://cynbit.in/contact` was attempted and failed (`net::ERR_INTERNET_DISCONNECTED` / safety guard). The button changed to **`"ARCHITECTING CONNECTION..."` (`disabled=true`)** at `+0.51s` and remained disabled at `+2.03s` with **zero inline error message or alert (`alerts=[]`, `err_in_form=false`)**. *(Caveat: the timed newsletter popup appeared over the form around `+5s`, interrupting automated inspection of the Contact button at `+5s` and `+10s`; candidate's manual check noted the loading state can persist.)*
- **Evidence:** `reports/phase5_verification.json`, `screenshots/phase5_contact_offline_submit.png`.
- **Impact:** Users experiencing intermittent connectivity receive no clear failure feedback or retry button after submitting.
- **Fix:** Wrap form submission `fetch` in `try/catch/finally` with a request timeout, always reset `isSubmitting=false` in `finally`, and display an accessible `role="alert"` error message with retry guidance.
- **Reproducibility:** Verified loading state + missing error feedback on offline submit; recommend engineering review with the newsletter popup suppressed.

---

### Excluded Non-Bug Observations (Distinguished from Website Defects)
- **Expected offline network errors** (`net::ERR_INTERNET_DISCONNECTED` on popup avatars/resources while offline).
- **Potential browser-extension scripts/errors** observed during candidate manual Lighthouse Run 1 (cache-clearing timeout + extension interference) — **not** attributed to Cynbit.
- **Safety-guard-aborted requests** (`net::ERR_BLOCKED_BY_CLIENT.Inspector` on Edge & analytics POSTs) — caused by audit tooling.
- **Phase 2 pre-scroll lazy images** — verified `0` genuinely broken images after scrolling.
- **Simple JS contrast sampler (`1.05:1` on gradient cards)** — transparent gradient wrapper fallback; requires manual DevTools verification.
- **Passive HTTP security headers** — tracked as **hardening recommendations**, not confirmed exploitable vulnerabilities.
