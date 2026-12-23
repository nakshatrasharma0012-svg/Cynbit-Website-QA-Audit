"""Phase 3 non-destructive deep audit for Cynbit Website Quality Audit.

Covers:
1. Lazy-image deep retest (smooth scroll, bounded wait, classification)
2. Advanced responsive checks across 360x800, 390x844, 768x1024, 1440x900
3. Keyboard-only accessibility (Tab, Shift+Tab, Enter, Escape), focus visibility,
   heading hierarchy, accessible names, and sampled color contrast
4. Cross-browser smoke test on installed Microsoft Edge (channel="msedge")
5. Laboratory performance timing (TTFB, FCP, LCP, CLS, DCL, Load)
6. Passive security observations (HTTPS, standard headers, mixed content, privacy links)

Strict safety: zero real submissions; all mutating HTTP requests aborted.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.sync_api import BrowserContext, Page, sync_playwright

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

VIEWPORTS = [
    ("mobile_360", {"width": 360, "height": 800}, True),
    ("mobile_390", {"width": 390, "height": 844}, True),
    ("tablet_768", {"width": 768, "height": 1024}, False),
    ("desktop_1440", {"width": 1440, "height": 900}, False),
]


def install_safety_guard(context: BrowserContext, blocked: list[dict[str, Any]]) -> None:
    def handle(route) -> None:
        req = route.request
        if req.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
            blocked.append({"method": req.method, "url": req.url})
            route.abort("blockedbyclient")
            return
        route.continue_()

    context.route("**/*", handle)


def run_lazy_image_retest(page: Page) -> dict[str, Any]:
    results = {}
    for name, url in CORE_PAGES.items():
        img_failures: list[dict[str, Any]] = []

        def on_resp(resp) -> None:
            if resp.request.resource_type == "image" and resp.status >= 400:
                img_failures.append({"url": resp.url, "status": resp.status})

        page.on("response", on_resp)
        page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(800)

        # Realistic incremental scroll down and back up
        page.evaluate(
            """async () => {
                const maxY = Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);
                const step = Math.max(300, Math.floor(window.innerHeight * 0.65));
                for (let y = 0; y <= maxY; y += step) {
                    window.scrollTo(0, y);
                    await new Promise(r => setTimeout(r, 250));
                }
                window.scrollTo(0, maxY);
                await new Promise(r => setTimeout(r, 1500));
                // Force-scroll any still-incomplete images directly into view
                const imgs = Array.from(document.querySelectorAll('img'));
                for (const img of imgs) {
                    if (!img.complete || img.naturalWidth === 0) {
                        img.scrollIntoView({ behavior: 'instant', block: 'center' });
                        await new Promise(r => setTimeout(r, 400));
                    }
                }
                window.scrollTo(0, 0);
                await new Promise(r => setTimeout(r, 1000));
            }"""
        )

        # Bounded decode wait for images
        page.evaluate(
            """async () => {
                const imgs = Array.from(document.querySelectorAll('img'));
                await Promise.all(imgs.map(img => {
                    if (img.complete && img.naturalWidth > 0) return Promise.resolve();
                    return new Promise(resolve => {
                        const timer = setTimeout(resolve, 2500);
                        img.addEventListener('load', () => { clearTimeout(timer); resolve(); }, { once: true });
                        img.addEventListener('error', () => { clearTimeout(timer); resolve(); }, { once: true });
                    });
                }));
            }"""
        )

        img_audit = page.evaluate(
            """() => {
                const imgs = Array.from(document.querySelectorAll('img')).map(img => {
                    const rect = img.getBoundingClientRect();
                    const style = window.getComputedStyle(img);
                    const alt = img.getAttribute('alt') || '';
                    const src = img.getAttribute('src') || '';
                    const currentSrc = img.currentSrc || '';
                    const loading = img.getAttribute('loading') || '';
                    const isHidden = style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0' || (rect.width === 0 && rect.height === 0);
                    const isDecorative = /pattern|texture|bg|background/i.test(alt + ' ' + src) || alt.trim() === '';
                    return {
                        src,
                        currentSrc,
                        alt,
                        loading,
                        complete: img.complete,
                        naturalWidth: img.naturalWidth,
                        naturalHeight: img.naturalHeight,
                        renderedWidth: Math.round(rect.width),
                        renderedHeight: Math.round(rect.height),
                        isHidden,
                        isDecorative,
                    };
                });
                const loaded = imgs.filter(i => i.complete && i.naturalWidth > 0);
                const partialDecode = imgs.filter(i => !i.complete && i.naturalWidth > 0);
                const stillZero = imgs.filter(i => i.naturalWidth === 0);
                return {
                    total: imgs.length,
                    loadedCount: loaded.length,
                    partialDecodeCount: partialDecode.length,
                    stillZeroCount: stillZero.length,
                    partialDecodeSamples: partialDecode.slice(0, 10),
                    stillZeroItems: stillZero,
                };
            }"""
        )
        page.remove_listener("response", on_resp)
        results[name] = {
            "url": url,
            "http_image_errors": img_failures,
            **img_audit,
        }
        print(
            f"[IMG] {name}: total={img_audit['total']} loaded={img_audit['loadedCount']} "
            f"partial={img_audit['partialDecodeCount']} zero={img_audit['stillZeroCount']} "
            f"http_err={len(img_failures)}"
        )
    return results


def run_responsive_matrix(browser) -> dict[str, Any]:
    results: dict[str, Any] = {}
    for vp_name, vp, is_mobile in VIEWPORTS:
        ctx = browser.new_context(viewport=vp, is_mobile=is_mobile, has_touch=is_mobile)
        blocked: list[dict[str, Any]] = []
        install_safety_guard(ctx, blocked)
        page = ctx.new_page()
        vp_res = {}
        for name, url in CORE_PAGES.items():
            page.goto(url, wait_until="load", timeout=30000)
            page.wait_for_timeout(800)
            metrics = page.evaluate(
                """() => {
                    const overflow = document.documentElement.scrollWidth > window.innerWidth + 1;
                    const header = document.querySelector('header');
                    const hRect = header ? header.getBoundingClientRect() : null;
                    const bodyFontSize = parseFloat(window.getComputedStyle(document.body).fontSize || '0');
                    const clippedHeaders = [];
                    if (header && hRect) {
                        for (const el of header.querySelectorAll('a, button')) {
                            const r = el.getBoundingClientRect();
                            if (r.width > 0 && r.height > 0 && r.right > hRect.right + 2) {
                                clippedHeaders.push((el.innerText || '').trim().slice(0, 30));
                            }
                        }
                    }
                    // Check contact form input usability if present
                    const formInputs = Array.from(document.querySelectorAll('form input, form textarea')).filter(el => {
                        const t = (el.getAttribute('type') || '').toLowerCase();
                        return t !== 'hidden' && t !== 'submit' && t !== 'button';
                    }).map(el => {
                        const r = el.getBoundingClientRect();
                        return {
                            name: el.getAttribute('name') || '',
                            width: Math.round(r.width),
                            height: Math.round(r.height),
                            overflowsViewport: r.right > window.innerWidth + 2 || r.left < -2,
                        };
                    });
                    // Check oversized text clipping / horizontal offenders
                    const offenders = [];
                    for (const el of document.querySelectorAll('main *, section *')) {
                        const r = el.getBoundingClientRect();
                        if (r.width > 0 && r.right > window.innerWidth + 4 && window.getComputedStyle(el).position !== 'fixed') {
                            const tag = el.tagName.toLowerCase();
                            if (['img', 'section', 'div', 'h1', 'h2', 'button', 'a'].includes(tag)) {
                                offenders.push({ tag, right: Math.round(r.right), innerWidth: window.innerWidth, text: (el.innerText || '').trim().slice(0, 35) });
                                if (offenders.length >= 5) break;
                            }
                        }
                    }
                    return {
                        innerWidth: window.innerWidth,
                        scrollWidth: document.documentElement.scrollWidth,
                        hasHorizontalOverflow: overflow,
                        bodyFontSizePx: bodyFontSize,
                        headerHeightPx: hRect ? Math.round(hRect.height) : 0,
                        clippedHeaderItems: clippedHeaders,
                        formInputs,
                        rightEdgeOffenders: offenders,
                    };
                }"""
            )
            vp_res[name] = metrics
            # Capture representative screenshots for 360x800 and 768x1024 on key pages
            if vp_name == "mobile_360" and name in ("home", "contact"):
                page.screenshot(path=str(SCREENSHOTS_DIR / f"phase3_360_{name}.png"), full_page=False)
            elif vp_name == "tablet_768" and name in ("home", "contact", "bitelevate"):
                page.screenshot(path=str(SCREENSHOTS_DIR / f"phase3_768_{name}.png"), full_page=False)
            elif vp_name == "desktop_1440" and name == "contact":
                # Also capture contact form scrolled into view
                form_loc = page.locator("form").first
                if form_loc.count() > 0:
                    form_loc.scroll_into_view_if_needed()
                    page.wait_for_timeout(400)
                    page.screenshot(path=str(SCREENSHOTS_DIR / "phase3_1440_contact_form_scrolled.png"), full_page=False)
            print(
                f"[RESP] {vp_name} {name}: overflow={metrics['hasHorizontalOverflow']} "
                f"scrollW={metrics['scrollWidth']}/{metrics['innerWidth']} clippedHdr={len(metrics['clippedHeaderItems'])}"
            )
        results[vp_name] = vp_res
        ctx.close()
    return results


def run_accessibility_and_keyboard(browser) -> dict[str, Any]:
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    blocked: list[dict[str, Any]] = []
    install_safety_guard(ctx, blocked)
    page = ctx.new_page()

    # 1. Keyboard Tab & Shift+Tab + Focus indicator audit on Home
    page.goto(CORE_PAGES["home"], wait_until="load", timeout=30000)
    page.wait_for_timeout(1000)
    tab_stops = []
    for _ in range(10):
        page.keyboard.press("Tab")
        page.wait_for_timeout(120)
        info = page.evaluate(
            """() => {
                const el = document.activeElement;
                if (!el || el === document.body) return null;
                const s = window.getComputedStyle(el);
                return {
                    tag: el.tagName.toLowerCase(),
                    text: (el.innerText || el.getAttribute('aria-label') || el.getAttribute('alt') || '').trim().replace(/\\s+/g, ' ').slice(0, 40),
                    role: el.getAttribute('role') || '',
                    outline: s.outline,
                    outlineStyle: s.outlineStyle,
                    outlineWidth: s.outlineWidth,
                    boxShadow: s.boxShadow,
                    hasVisibleFocus: (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth || '0') > 0) || (s.boxShadow && s.boxShadow !== 'none'),
                };
            }"""
        )
        if info:
            tab_stops.append(info)

    # Shift+Tab back 1 step
    before_shift = page.evaluate("() => (document.activeElement?.innerText || '').trim().slice(0, 40)")
    page.keyboard.press("Shift+Tab")
    page.wait_for_timeout(120)
    after_shift = page.evaluate("() => (document.activeElement?.innerText || '').trim().slice(0, 40)")

    # Enter & Escape test on first header dropdown button
    dd = page.locator("header button, nav button").first
    dd.focus()
    page.wait_for_timeout(150)
    page.keyboard.press("Enter")
    page.wait_for_timeout(400)
    dd_open_visible = page.evaluate(
        """() => Array.from(document.querySelectorAll('header a, nav a')).some(a => /our story/i.test(a.innerText || '') && a.getBoundingClientRect().width > 0)"""
    )
    page.screenshot(path=str(SCREENSHOTS_DIR / "phase3_a11y_keyboard_dropdown.png"), full_page=False)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    dd_closed_after_esc = not page.evaluate(
        """() => Array.from(document.querySelectorAll('header a, nav a')).some(a => /our story/i.test(a.innerText || '') && a.getBoundingClientRect().width > 0)"""
    )

    # 2. Heading hierarchy + accessible names + sampled WCAG contrast across core pages
    page_a11y = {}
    for name, url in CORE_PAGES.items():
        page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(700)
        data = page.evaluate(
            """() => {
                // Headings
                const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,h6')).map(h => ({
                    level: parseInt(h.tagName.substring(1), 10),
                    text: (h.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 60),
                })).filter(h => h.text.length > 0);
                const skippedLevels = [];
                for (let i = 1; i < headings.length; i++) {
                    if (headings[i].level > headings[i - 1].level + 1) {
                        skippedLevels.push({ from: headings[i - 1].level, to: headings[i].level, text: headings[i].text });
                    }
                }

                // Unlabelled buttons/links
                const unnamedButtons = Array.from(document.querySelectorAll('button')).filter(b => {
                    const r = b.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) return false;
                    const txt = (b.innerText || b.getAttribute('aria-label') || b.getAttribute('title') || '').trim();
                    return txt.length === 0;
                }).length;
                const unnamedLinks = Array.from(document.querySelectorAll('a')).filter(a => {
                    const r = a.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) return false;
                    const txt = (a.innerText || a.getAttribute('aria-label') || a.getAttribute('title') || '').trim();
                    const imgAlt = a.querySelector('img[alt]')?.getAttribute('alt')?.trim() || '';
                    return txt.length === 0 && imgAlt.length === 0;
                }).map(a => a.getAttribute('href') || '');

                // Simple WCAG contrast sampler (handles solid rgb/rgba backgrounds)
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

                const lowContrastSamples = [];
                const sampled = Array.from(document.querySelectorAll('h1, h2, h3, p, a, button, label')).slice(0, 80);
                for (const el of sampled) {
                    const r = el.getBoundingClientRect();
                    const text = (el.innerText || '').trim().replace(/\\s+/g, ' ');
                    if (r.width === 0 || r.height === 0 || !text || text.length > 80) continue;
                    const st = window.getComputedStyle(el);
                    const fg = parseRgb(st.color);
                    const bg = effectiveBg(el);
                    if (!fg || !bg) continue;
                    const fontSize = parseFloat(st.fontSize || '16');
                    const isBold = parseInt(st.fontWeight || '400', 10) >= 700;
                    const isLarge = fontSize >= 24 || (isBold && fontSize >= 18.66);
                    const ratio = contrast(fg, bg);
                    const threshold = isLarge ? 3.0 : 4.5;
                    if (ratio < threshold) {
                        lowContrastSamples.push({
                            tag: el.tagName.toLowerCase(),
                            text: text.slice(0, 40),
                            fg: st.color,
                            bg: `rgb(${bg.r}, ${bg.g}, ${bg.b})`,
                            fontSizePx: fontSize,
                            ratio: Math.round(ratio * 100) / 100,
                            threshold,
                        });
                    }
                }

                return {
                    headingCount: headings.length,
                    skippedHeadingLevels: skippedLevels,
                    unnamedButtons,
                    unnamedLinks,
                    lowContrastSamplesCount: lowContrastSamples.length,
                    lowContrastSamples: lowContrastSamples.slice(0, 8),
                };
            }"""
        )
        page_a11y[name] = data
        print(
            f"[A11Y] {name}: skippedHeadings={len(data['skippedHeadingLevels'])} "
            f"unnamedBtns={data['unnamedButtons']} unnamedLinks={len(data['unnamedLinks'])} "
            f"lowContrast={data['lowContrastSamplesCount']}"
        )

    ctx.close()
    return {
        "keyboard_tab_stops": tab_stops,
        "shift_tab_moved": before_shift != after_shift,
        "shift_tab_before": before_shift,
        "shift_tab_after": after_shift,
        "dropdown_enter_opens": dd_open_visible,
        "dropdown_escape_closes": dd_closed_after_esc,
        "pages": page_a11y,
    }


def run_edge_smoke_test(playwright) -> dict[str, Any]:
    try:
        edge = playwright.chromium.launch(channel="msedge", headless=True)
    except Exception as exc:
        return {"available": False, "error": str(exc)}

    version = edge.version
    ctx = edge.new_context(viewport={"width": 1440, "height": 900})
    blocked: list[dict[str, Any]] = []
    install_safety_guard(ctx, blocked)
    page = ctx.new_page()
    pages_res = {}
    for name, url in CORE_PAGES.items():
        console_errors: list[str] = []

        def on_console(msg) -> None:
            if msg.type == "error":
                console_errors.append(msg.text)

        page.on("console", on_console)
        resp = page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(800)
        dom = page.evaluate(
            """() => ({
                title: document.title,
                h1Count: document.querySelectorAll('h1').length,
                overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
                nestedMains: Array.from(document.querySelectorAll('main')).filter(m => m.parentElement && m.parentElement.closest('main')).length,
                anchorsWithButtons: Array.from(document.querySelectorAll('a')).filter(a => a.querySelector('button')).length,
                formValidEmpty: document.querySelector('form') ? document.querySelector('form').checkValidity() : null,
            })"""
        )
        page.remove_listener("console", on_console)
        pages_res[name] = {
            "status": resp.status if resp else None,
            "console_errors": console_errors,
            **dom,
        }
        if name == "home":
            page.screenshot(path=str(SCREENSHOTS_DIR / "phase3_edge_home.png"), full_page=False)
        print(f"[EDGE {version}] {name}: status={resp.status if resp else None} overflow={dom['overflow']} errs={len(console_errors)}")

    ctx.close()
    edge.close()
    return {"available": True, "browser": "msedge", "version": version, "viewport": "1440x900", "pages": pages_res}


def run_lab_performance(browser) -> dict[str, Any]:
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    blocked: list[dict[str, Any]] = []
    install_safety_guard(ctx, blocked)
    page = ctx.new_page()

    # Inject PerformanceObservers before navigation
    page.add_init_script(
        """() => {
            window.__qaPerf = { lcp: null, cls: 0, fcp: null };
            try {
                new PerformanceObserver(list => {
                    const entries = list.getEntries();
                    if (entries.length) window.__qaPerf.lcp = Math.round(entries[entries.length - 1].startTime);
                }).observe({ type: 'largest-contentful-paint', buffered: true });
            } catch (e) {}
            try {
                new PerformanceObserver(list => {
                    for (const entry of list.getEntries()) {
                        if (!entry.hadRecentInput) window.__qaPerf.cls += entry.value;
                    }
                }).observe({ type: 'layout-shift', buffered: true });
            } catch (e) {}
            try {
                new PerformanceObserver(list => {
                    for (const entry of list.getEntries()) {
                        if (entry.name === 'first-contentful-paint') window.__qaPerf.fcp = Math.round(entry.startTime);
                    }
                }).observe({ type: 'paint', buffered: true });
            } catch (e) {}
        }"""
    )

    results = {}
    for name, url in CORE_PAGES.items():
        page.goto(url, wait_until="load", timeout=30000)
        page.wait_for_timeout(1500)
        perf = page.evaluate(
            """() => {
                const nav = performance.getEntriesByType('navigation')[0];
                const resources = performance.getEntriesByType('resource') || [];
                const totalTransferBytes = resources.reduce((sum, r) => sum + (r.transferSize || 0), 0);
                const largestResources = resources
                    .map(r => ({ name: r.name.split('/').slice(-1)[0].split('?')[0].slice(0, 45), type: r.initiatorType, bytes: r.transferSize || 0, duration_ms: Math.round(r.duration) }))
                    .sort((a, b) => b.bytes - a.bytes)
                    .slice(0, 5);
                return {
                    ttfb_ms: nav ? Math.round(nav.responseStart - nav.requestStart) : null,
                    fcp_ms: window.__qaPerf.fcp,
                    lcp_ms: window.__qaPerf.lcp,
                    cls: Math.round((window.__qaPerf.cls || 0) * 10000) / 10000,
                    dom_content_loaded_ms: nav ? Math.round(nav.domContentLoadedEventEnd) : null,
                    load_event_ms: nav ? Math.round(nav.loadEventEnd) : null,
                    resource_count: resources.length,
                    total_transfer_kb: Math.round(totalTransferBytes / 1024),
                    top_resources: largestResources,
                };
            }"""
        )
        results[name] = perf
        print(
            f"[PERF] {name}: TTFB={perf['ttfb_ms']}ms FCP={perf['fcp_ms']}ms "
            f"LCP={perf['lcp_ms']}ms CLS={perf['cls']} Load={perf['load_event_ms']}ms "
            f"Transfer={perf['total_transfer_kb']}KB ({perf['resource_count']} res)"
        )
    ctx.close()
    return results


def run_passive_security(browser) -> dict[str, Any]:
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    blocked: list[dict[str, Any]] = []
    install_safety_guard(ctx, blocked)
    page = ctx.new_page()

    # Check HTTP -> HTTPS redirect
    http_resp = page.goto("http://cynbit.in/", wait_until="domcontentloaded", timeout=20000)
    http_final_url = page.url

    # Check response headers on HTTPS home
    home_resp = page.goto(CORE_PAGES["home"], wait_until="load", timeout=30000)
    headers = {k.lower(): v for k, v in (home_resp.headers if home_resp else {}).items()}
    tracked_headers = [
        "strict-transport-security",
        "content-security-policy",
        "x-content-type-options",
        "x-frame-options",
        "referrer-policy",
        "permissions-policy",
        "server",
        "x-powered-by",
    ]
    header_summary = {h: headers.get(h, None) for h in tracked_headers}

    # Mixed content & privacy link check
    mixed_check = page.evaluate(
        """() => {
            const resources = performance.getEntriesByType('resource').map(r => r.name);
            const httpAssets = resources.filter(u => u.startsWith('http://'));
            const privacyLink = Array.from(document.querySelectorAll('a')).find(a => /privacy/i.test((a.innerText || '') + ' ' + (a.href || '')));
            const termsLink = Array.from(document.querySelectorAll('a')).find(a => /terms/i.test((a.innerText || '') + ' ' + (a.href || '')));
            return {
                mixedContentHttpAssets: httpAssets,
                hasPrivacyLink: Boolean(privacyLink),
                privacyHref: privacyLink ? privacyLink.href : null,
                hasTermsLink: Boolean(termsLink),
                termsHref: termsLink ? termsLink.href : null,
            };
        }"""
    )

    # Ordinary form data handling check on /contact
    page.goto(CORE_PAGES["contact"], wait_until="load", timeout=30000)
    form_sec = page.evaluate(
        """() => {
            const f = document.querySelector('form');
            if (!f) return null;
            return {
                method: (f.getAttribute('method') || 'get (JS-handled)').toLowerCase(),
                action: f.getAttribute('action') || '(none / client-side handler)',
                actionIsHttp: (f.getAttribute('action') || '').startsWith('http://'),
                hasAutocompleteAttrs: Array.from(f.querySelectorAll('input, textarea')).some(i => i.hasAttribute('autocomplete')),
            };
        }"""
    )

    ctx.close()
    print(f"[SEC] http->https final={http_final_url} mixed={len(mixed_check['mixedContentHttpAssets'])}")
    return {
        "http_to_https_final_url": http_final_url,
        "http_redirected_to_https": http_final_url.startswith("https://"),
        "security_headers": header_summary,
        "mixed_content_and_legal_links": mixed_check,
        "contact_form_attributes": form_sec,
    }


def main() -> int:
    out: dict[str, Any] = {
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "chrome_version": None,
    }
    with sync_playwright() as p:
        chrome = p.chromium.launch(channel="chrome", headless=True)
        out["chrome_version"] = chrome.version

        ctx = chrome.new_context(viewport={"width": 1440, "height": 900})
        blocked: list[dict[str, Any]] = []
        install_safety_guard(ctx, blocked)
        page = ctx.new_page()
        out["lazy_image_retest"] = run_lazy_image_retest(page)
        ctx.close()

        out["responsive_matrix"] = run_responsive_matrix(chrome)
        out["accessibility_and_keyboard"] = run_accessibility_and_keyboard(chrome)
        out["lab_performance"] = run_lab_performance(chrome)
        out["passive_security"] = run_passive_security(chrome)
        chrome.close()

        out["edge_smoke_test"] = run_edge_smoke_test(p)
        out["blocked_mutating_requests"] = blocked

    dest = REPORTS_DIR / "phase3_evidence.json"
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")

    # Save lab perf separately too
    (PERF_DIR / "phase3_lab_metrics.json").write_text(
        json.dumps(
            {
                "note": "Laboratory single-run Playwright PerformanceObserver metrics (Chrome 159 headless, 1440x900). Not field CrUX/CWV.",
                "run_timestamp": out["run_timestamp"],
                "chrome_version": out["chrome_version"],
                "metrics": out["lab_performance"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved Phase 3 evidence to {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
