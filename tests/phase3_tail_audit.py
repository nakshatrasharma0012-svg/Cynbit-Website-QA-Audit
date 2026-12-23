"""Phase 3 tail audit: Accessibility details, Lab Performance (FCP/LCP/CLS/TTFB),
Passive Security headers, and Microsoft Edge smoke test (low-volume)."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "reports"
SCREENSHOTS_DIR = ROOT_DIR / "screenshots"
PERF_DIR = ROOT_DIR / "performance_results"

CORE_PAGES = {
    "home": "https://cynbit.in/",
    "services": "https://cynbit.in/services",
    "careers": "https://cynbit.in/careers",
    "bitelevate": "https://cynbit.in/bitelevate",
    "contact": "https://cynbit.in/contact",
}


def install_safety_guard(context, blocked: list[dict[str, Any]]) -> None:
    def handle(route) -> None:
        if route.request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
            blocked.append({"method": route.request.method, "url": route.request.url})
            route.abort("blockedbyclient")
            return
        route.continue_()

    context.route("**/*", handle)


def main() -> int:
    blocked: list[dict[str, Any]] = []
    out: dict[str, Any] = {
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
    }

    with sync_playwright() as p:
        chrome = p.chromium.launch(channel="chrome", headless=True)
        out["chrome_version"] = chrome.version

        # 1. Keyboard + Accessibility details (Chrome 1440x900)
        ctx = chrome.new_context(viewport={"width": 1440, "height": 900})
        install_safety_guard(ctx, blocked)
        page = ctx.new_page()

        page.goto(CORE_PAGES["home"], wait_until="load", timeout=30000)
        page.wait_for_timeout(1000)

        tab_stops = []
        for _ in range(10):
            page.keyboard.press("Tab")
            page.wait_for_timeout(100)
            info = page.evaluate(
                """() => {
                    const el = document.activeElement;
                    if (!el || el === document.body) return null;
                    const s = window.getComputedStyle(el);
                    return {
                        tag: el.tagName.toLowerCase(),
                        text: (el.innerText || el.getAttribute('aria-label') || el.getAttribute('alt') || '').trim().replace(/\\s+/g, ' ').slice(0, 40),
                        outlineStyle: s.outlineStyle,
                        outlineWidth: s.outlineWidth,
                        boxShadow: s.boxShadow !== 'none',
                        hasVisibleFocus: (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth || '0') > 0) || (s.boxShadow && s.boxShadow !== 'none'),
                    };
                }"""
            )
            if info:
                tab_stops.append(info)

        before_shift = page.evaluate("() => (document.activeElement?.innerText || '').trim().slice(0, 40)")
        page.keyboard.press("Shift+Tab")
        page.wait_for_timeout(100)
        after_shift = page.evaluate("() => (document.activeElement?.innerText || '').trim().slice(0, 40)")

        dd = page.locator("header button, nav button").first
        dd.focus()
        page.wait_for_timeout(150)
        page.keyboard.press("Enter")
        page.wait_for_timeout(350)
        dd_open = page.evaluate(
            """() => Array.from(document.querySelectorAll('header a, nav a')).some(a => /our story/i.test(a.innerText || '') && a.getBoundingClientRect().width > 0)"""
        )
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        dd_closed_esc = not page.evaluate(
            """() => Array.from(document.querySelectorAll('header a, nav a')).some(a => /our story/i.test(a.innerText || '') && a.getBoundingClientRect().width > 0)"""
        )

        # Unnamed links & low-contrast details on Home + heading skip samples
        a11y_detail = page.evaluate(
            """() => {
                const unnamedLinks = Array.from(document.querySelectorAll('a')).filter(a => {
                    const r = a.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) return false;
                    const txt = (a.innerText || a.getAttribute('aria-label') || a.getAttribute('title') || '').trim();
                    const imgAlt = a.querySelector('img[alt]')?.getAttribute('alt')?.trim() || '';
                    return txt.length === 0 && imgAlt.length === 0;
                }).map(a => ({ href: a.getAttribute('href') || '', html: a.innerHTML.slice(0, 90) }));

                const parseRgb = str => {
                    const m = (str || '').match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?\\)/);
                    if (!m) return null;
                    return { r: +m[1], g: +m[2], b: +m[3], a: m[4] !== undefined ? +m[4] : 1 };
                };
                const lum = c => {
                    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
                    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
                };
                const contrast = (c1, c2) => {
                    const l1 = lum(c1), l2 = lum(c2);
                    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
                };
                const effectiveBg = el => {
                    let cur = el;
                    while (cur) {
                        const c = parseRgb(window.getComputedStyle(cur).backgroundColor);
                        if (c && c.a >= 0.85) return c;
                        cur = cur.parentElement;
                    }
                    return { r: 255, g: 255, b: 255, a: 1 };
                };
                const lowContrast = [];
                for (const el of Array.from(document.querySelectorAll('h1,h2,h3,p,a,button,label')).slice(0, 80)) {
                    const r = el.getBoundingClientRect();
                    const text = (el.innerText || '').trim().replace(/\\s+/g, ' ');
                    if (r.width === 0 || r.height === 0 || !text || text.length > 80) continue;
                    const st = window.getComputedStyle(el);
                    const fg = parseRgb(st.color);
                    const bg = effectiveBg(el);
                    if (!fg || !bg) continue;
                    const fs = parseFloat(st.fontSize || '16');
                    const isBold = parseInt(st.fontWeight || '400', 10) >= 700;
                    const threshold = (fs >= 24 || (isBold && fs >= 18.66)) ? 3.0 : 4.5;
                    const ratio = contrast(fg, bg);
                    if (ratio < threshold) {
                        lowContrast.push({ tag: el.tagName.toLowerCase(), text: text.slice(0, 40), fg: st.color, bg: `rgb(${bg.r},${bg.g},${bg.b})`, ratio: Math.round(ratio * 100) / 100, threshold });
                    }
                }
                const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => ({
                    level: parseInt(h.tagName.substring(1), 10),
                    text: (h.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 50),
                })).filter(h => h.text);
                const skipped = [];
                for (let i = 1; i < headings.length; i++) {
                    if (headings[i].level > headings[i - 1].level + 1) {
                        skipped.push({ from: headings[i - 1].level, to: headings[i].level, text: headings[i].text });
                    }
                }
                return { unnamedLinks, lowContrast, skippedHeadings: skipped };
            }"""
        )

        # Verify mobile clipped header items are off-canvas closed drawer
        out["accessibility_keyboard"] = {
            "tab_stops": tab_stops,
            "shift_tab_moved": before_shift != after_shift,
            "dropdown_enter_opens": dd_open,
            "dropdown_escape_closes": dd_closed_esc,
            "home_a11y_detail": a11y_detail,
        }
        print(
            f"[KBD] tab_stops={len(tab_stops)} shift_moved={before_shift != after_shift} "
            f"enter_opens={dd_open} esc_closes={dd_closed_esc} unnamedLinks={len(a11y_detail['unnamedLinks'])} "
            f"lowContrast={len(a11y_detail['lowContrast'])}"
        )

        # 2. Lab Performance (safe buffered PerformanceObserver lookup)
        perf_res = {}
        for name, url in CORE_PAGES.items():
            page.goto(url, wait_until="load", timeout=30000)
            page.wait_for_timeout(1200)
            perf = page.evaluate(
                """() => {
                    const nav = performance.getEntriesByType('navigation')[0];
                    const paints = performance.getEntriesByType('paint') || [];
                    const fcpEntry = paints.find(e => e.name === 'first-contentful-paint');
                    let lcp = null;
                    try {
                        const lcps = performance.getEntriesByType('largest-contentful-paint') || [];
                        if (lcps.length) lcp = Math.round(lcps[lcps.length - 1].startTime);
                    } catch (e) {}
                    let cls = 0;
                    try {
                        for (const ls of (performance.getEntriesByType('layout-shift') || [])) {
                            if (!ls.hadRecentInput) cls += ls.value;
                        }
                    } catch (e) {}
                    const resources = performance.getEntriesByType('resource') || [];
                    const totalBytes = resources.reduce((s, r) => s + (r.transferSize || 0), 0);
                    return {
                        ttfb_ms: nav ? Math.round(nav.responseStart - nav.requestStart) : null,
                        fcp_ms: fcpEntry ? Math.round(fcpEntry.startTime) : null,
                        lcp_ms: lcp,
                        cls: Math.round(cls * 10000) / 10000,
                        dom_content_loaded_ms: nav ? Math.round(nav.domContentLoadedEventEnd) : null,
                        load_event_ms: nav ? Math.round(nav.loadEventEnd) : null,
                        resource_count: resources.length,
                        total_transfer_kb: Math.round(totalBytes / 1024),
                    };
                }"""
            )
            perf_res[name] = perf
            print(
                f"[PERF] {name}: TTFB={perf['ttfb_ms']}ms FCP={perf['fcp_ms']}ms "
                f"DCL={perf['dom_content_loaded_ms']}ms Load={perf['load_event_ms']}ms "
                f"Transfer={perf['total_transfer_kb']}KB ({perf['resource_count']} res)"
            )
        out["lab_performance"] = perf_res

        # 3. Passive Security Observations
        page.goto("http://cynbit.in/", wait_until="domcontentloaded", timeout=20000)
        http_final_url = page.url

        home_resp = page.goto(CORE_PAGES["home"], wait_until="load", timeout=30000)
        headers = {k.lower(): v for k, v in (home_resp.headers if home_resp else {}).items()}
        tracked = [
            "strict-transport-security",
            "content-security-policy",
            "x-content-type-options",
            "x-frame-options",
            "referrer-policy",
            "permissions-policy",
            "server",
            "x-powered-by",
        ]
        sec_headers = {h: headers.get(h) for h in tracked}

        mixed_legal = page.evaluate(
            """() => {
                const res = performance.getEntriesByType('resource').map(r => r.name);
                const httpAssets = res.filter(u => u.startsWith('http://'));
                const privacy = Array.from(document.querySelectorAll('a')).find(a => /privacy/i.test((a.innerText || '') + ' ' + (a.href || '')));
                const terms = Array.from(document.querySelectorAll('a')).find(a => /terms/i.test((a.innerText || '') + ' ' + (a.href || '')));
                return {
                    mixed_content_http_assets: httpAssets,
                    has_privacy_link: Boolean(privacy),
                    privacy_href: privacy ? privacy.href : null,
                    has_terms_link: Boolean(terms),
                    terms_href: terms ? terms.href : null,
                };
            }"""
        )

        page.goto(CORE_PAGES["contact"], wait_until="load", timeout=30000)
        form_sec = page.evaluate(
            """() => {
                const f = document.querySelector('form');
                if (!f) return null;
                return {
                    method: (f.getAttribute('method') || 'get (JS-handled)').toLowerCase(),
                    action: f.getAttribute('action') || '(none / client-side handler)',
                    action_is_http: (f.getAttribute('action') || '').startsWith('http://'),
                    has_autocomplete_attrs: Array.from(f.querySelectorAll('input, textarea')).some(i => i.hasAttribute('autocomplete')),
                };
            }"""
        )
        out["passive_security"] = {
            "http_to_https_final_url": http_final_url,
            "http_redirected_to_https": http_final_url.startswith("https://"),
            "security_headers": sec_headers,
            "mixed_content_and_legal_links": mixed_legal,
            "contact_form_attributes": form_sec,
        }
        print(f"[SEC] http->https={http_final_url.startswith('https://')} mixed={len(mixed_legal['mixed_content_http_assets'])} headers={sec_headers}")

        ctx.close()
        chrome.close()

        # 4. Microsoft Edge smoke test (1440x900)
        edge = p.chromium.launch(channel="msedge", headless=True)
        edge_ver = edge.version
        ectx = edge.new_context(viewport={"width": 1440, "height": 900})
        install_safety_guard(ectx, blocked)
        epage = ectx.new_page()
        edge_pages = {}
        for name, url in CORE_PAGES.items():
            errs: list[str] = []

            def on_c(msg) -> None:
                if msg.type == "error":
                    errs.append(msg.text)

            epage.on("console", on_c)
            resp = epage.goto(url, wait_until="load", timeout=30000)
            epage.wait_for_timeout(700)
            dom = epage.evaluate(
                """() => ({
                    title: document.title,
                    h1_count: document.querySelectorAll('h1').length,
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
                    nested_mains: Array.from(document.querySelectorAll('main')).filter(m => m.parentElement && m.parentElement.closest('main')).length,
                    anchors_with_buttons: Array.from(document.querySelectorAll('a')).filter(a => a.querySelector('button')).length,
                    form_valid_empty: document.querySelector('form') ? document.querySelector('form').checkValidity() : null,
                })"""
            )
            epage.remove_listener("console", on_c)
            edge_pages[name] = {
                "status": resp.status if resp else None,
                "console_errors": errs,
                **dom,
            }
            if name == "home":
                epage.screenshot(path=str(SCREENSHOTS_DIR / "phase3_edge_home.png"), full_page=False)
            print(f"[EDGE {edge_ver}] {name}: status={resp.status if resp else None} overflow={dom['overflow']} errs={len(errs)}")
        ectx.close()
        edge.close()
        out["edge_smoke_test"] = {
            "available": True,
            "browser": "Microsoft Edge",
            "version": edge_ver,
            "viewport": "1440x900",
            "pages": edge_pages,
        }
        out["blocked_mutating_requests"] = blocked

    (REPORTS_DIR / "phase3_tail_evidence.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    (PERF_DIR / "phase3_lab_metrics.json").write_text(
        json.dumps(
            {
                "note": "Laboratory single-run Playwright metrics (Chrome headless, 1440x900). Not field CrUX/Core Web Vitals.",
                "run_timestamp": out["run_timestamp"],
                "chrome_version": out["chrome_version"],
                "metrics": out["lab_performance"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print("Saved reports/phase3_tail_evidence.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
