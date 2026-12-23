# Cynbit Website Quality Audit — Prioritized Improvement Recommendations

**Target Website:** https://cynbit.in/  
**Candidate:** Nakshatra Sharma  
**Date:** 2026-12-23

Recommendations are ordered by priority (**P1 High**, **P2 Medium**, **P3 Low**) and separate confirmed bug fixes from hardening/optimization opportunities.

---

## P1 — High Priority

### 1. Add Programmatic Labels & `autoComplete` to Contact Form (`BUG-001`)
Assign unique `id` attributes and pair each visible label with `<label htmlFor="...">` on `fullName`, `email`, `company`, `industry`, and `message`.

### 2. Refactor `<a><button>` CTAs to Single Styled Links (`BUG-003`)
Replaces 50 invalid nested interactive elements across 9 pages and eliminates confirmed duplicate keyboard `Tab` stops (`"Start discovery"`).

---

## P2 — Medium Priority

### 3. Add Offline/Network Failure Recovery to Contact Form (`BUG-009`)
Wrap submission `fetch()` in `try/catch/finally` with a timeout: always reset loading state (`setSubmitting(false)`), preserve entered values, and show an accessible `role="alert"` error message with retry option.

### 4. Fix `320×568` Bottom Navigation Overflow (`BUG-008`)
Reduce horizontal padding/font-size or tighten grid layout inside the mobile fixed bottom `<nav>` below `360px` so the `CONTACT` tab is never clipped to `"CON"`.

### 5. Fix Header Dropdown ARIA & Keyboard `Enter` Support (`BUG-005`)
Add `aria-haspopup="menu"`, dynamic `aria-expanded`, `Enter`/`Space`/`Escape` keyboard handling, mobile `aria-label="Toggle navigation menu"`, and `aria-hidden="true"` on icon ligatures.

### 6. Remove Nested `<main>` Landmarks (`BUG-002`) & Duplicate `<title>` Suffix (`BUG-004`)
Keep one `<main>` in `app/layout.tsx` and keep `title.template` in `app/layout.tsx` without duplicating `| Cynbit Technologies` in route-level titles.

### 7. Add Standard HTTP Security Headers (Hardening Recommendation Only)
Not a confirmed exploit, but recommended defense-in-depth via Nginx / Next.js config:
- `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, and report-only `Content-Security-Policy`.
- Hide banners via `server_tokens off;` (Nginx) and `poweredByHeader: false` (`next.config.js`).

### 8. Re-Benchmark Performance in a Clean Profile
Both manual Lighthouse runs (Run 1: Perf `28`, LCP `12.9s`; Run 2: Perf `36`, LCP `3.9s`) are preliminary lab readings with extension/profile caveats. Re-run in a clean Incognito/dedicated profile (plus mobile throttling) and investigate `/` TTFB (`1846ms` lab) and TBT (`1330ms`–`6480ms`).

---

## P3 — Low Priority

### 9. Fix Heading Skips (`BUG-007`) & Contact Copy Typo (`BUG-006`)
Adjust `h2 → h4` skips to `h3` (preserving CSS styling) and change `", Our architects"` to `", our architects"` on `/contact`.

### 10. Host External Pattern/Avatar Assets Locally & Complete Staging E2E
- Host optimized copies of `i.pravatar.cc` and `transparenttextures.com` assets under `/public/`.
- Execute prohibited live flows (`TC-25` Contact submit, `TC-31` Careers apply, `TC-33` BitElevate Cashfree checkout) in a non-production staging environment.
- Spot-check Firefox, Safari, physical mobile devices, and DevTools contrast on gradient cards.
