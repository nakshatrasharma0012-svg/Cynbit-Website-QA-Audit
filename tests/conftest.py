"""Shared Playwright fixtures and non-destructive audit helpers for Cynbit QA Audit."""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

BASE_URL = "https://cynbit.in"
CORE_PAGES = {
    "home": f"{BASE_URL}/",
    "services": f"{BASE_URL}/services",
    "careers": f"{BASE_URL}/careers",
    "bitelevate": f"{BASE_URL}/bitelevate",
    "contact": f"{BASE_URL}/contact",
}

DESKTOP_VIEWPORT = {"width": 1440, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}

ROOT_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = ROOT_DIR / "reports"
SCREENSHOTS_DIR = ROOT_DIR / "screenshots"
PERF_DIR = ROOT_DIR / "performance_results"
LOGS_DIR = ROOT_DIR / "console_logs"
TEST_CASES_DIR = ROOT_DIR / "test_cases"

for d in (REPORTS_DIR, SCREENSHOTS_DIR, PERF_DIR, LOGS_DIR, TEST_CASES_DIR):
    d.mkdir(parents=True, exist_ok=True)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "page"


def install_safety_guard(context: BrowserContext, blocked_log: list[dict[str, Any]]) -> None:
    """Block all mutating HTTP requests (POST/PUT/PATCH/DELETE) to guarantee zero real submissions."""

    def handle_route(route) -> None:
        req = route.request
        if req.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
            url = req.url
            # Allow nothing mutating on target domain or third-party form endpoints
            parsed = urlparse(url)
            if parsed.netloc.endswith("cynbit.in") or any(
                kw in url.lower() for kw in ("form", "submit", "newsletter", "apply", "enroll", "razorpay", "stripe")
            ):
                blocked_log.append(
                    {
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "method": req.method,
                        "url": url,
                        "reason": "Safety guard blocked mutating submission request",
                    }
                )
                route.abort("blockedbyclient")
                return
        route.continue_()

    context.route("**/*", handle_route)


def collect_dom_audit(page: Page) -> dict[str, Any]:
    """Collect structural DOM, image, link, form, accessibility, and timing data from the current page."""
    return page.evaluate(
        """() => {
            const title = document.title || '';
            const metaDesc = document.querySelector('meta[name="description"]')?.getAttribute('content') || '';
            const canonical = document.querySelector('link[rel="canonical"]')?.getAttribute('href') || '';
            const h1s = Array.from(document.querySelectorAll('h1')).map(el => (el.innerText || '').trim()).filter(Boolean);

            // Images
            const images = Array.from(document.querySelectorAll('img')).map(img => ({
                src: img.getAttribute('src') || '',
                currentSrc: img.currentSrc || '',
                alt: img.getAttribute('alt'),
                loading: img.getAttribute('loading') || '',
                complete: img.complete,
                naturalWidth: img.naturalWidth,
                naturalHeight: img.naturalHeight,
            }));
            const brokenImages = images.filter(img => img.complete && img.naturalWidth === 0);
            const stillLoadingLazyImages = images.filter(img => !img.complete && img.loading === 'lazy');
            const missingAltImages = images.filter(img => img.alt === null || img.alt.trim() === '');

            // Links
            const anchors = Array.from(document.querySelectorAll('a')).map(a => {
                const text = (a.innerText || '').trim().replace(/\\s+/g, ' ');
                const ariaLabel = a.getAttribute('aria-label') || '';
                const href = a.getAttribute('href');
                const nestedButtons = a.querySelectorAll('button').length;
                const rect = a.getBoundingClientRect();
                return {
                    text,
                    ariaLabel,
                    href,
                    resolvedHref: href ? a.href : '',
                    nestedButtons,
                    visible: rect.width > 0 && rect.height > 0,
                    inHeader: Boolean(a.closest('header, nav')),
                    inFooter: Boolean(a.closest('footer')),
                };
            });

            // Nested interactive anchor->button
            const anchorsWithButtons = anchors
                .filter(a => a.nestedButtons > 0)
                .map(a => ({ text: a.text, href: a.href, nestedButtons: a.nestedButtons }));

            // Buttons wrapping anchors
            const buttonsWithAnchors = Array.from(document.querySelectorAll('button'))
                .filter(b => b.querySelectorAll('a').length > 0)
                .map(b => ({ text: (b.innerText || '').trim(), nestedAnchors: b.querySelectorAll('a').length }));

            // Main landmarks & nesting
            const mains = Array.from(document.querySelectorAll('main'));
            const nestedMains = mains.filter(m => m.parentElement && m.parentElement.closest('main')).length;

            // Form controls & label association
            const controls = Array.from(document.querySelectorAll('input, textarea, select'))
                .filter(el => {
                    const t = (el.getAttribute('type') || '').toLowerCase();
                    return t !== 'hidden' && t !== 'submit' && t !== 'button' && t !== 'reset';
                })
                .map(el => {
                    const id = el.getAttribute('id') || '';
                    const name = el.getAttribute('name') || '';
                    const type = el.getAttribute('type') || el.tagName.toLowerCase();
                    const placeholder = el.getAttribute('placeholder') || '';
                    const ariaLabel = el.getAttribute('aria-label') || '';
                    const ariaLabelledBy = el.getAttribute('aria-labelledby') || '';
                    const hasForLabel = id ? Boolean(document.querySelector(`label[for="${CSS.escape(id)}"]`)) : false;
                    const wrappedInLabel = Boolean(el.closest('label'));
                    const hasProgrammaticLabel = hasForLabel || wrappedInLabel || Boolean(ariaLabel.trim()) || Boolean(ariaLabelledBy.trim());
                    return {
                        tag: el.tagName.toLowerCase(),
                        type,
                        id,
                        name,
                        placeholder,
                        required: el.required || el.getAttribute('aria-required') === 'true',
                        minLength: el.minLength >= 0 ? el.minLength : null,
                        maxLength: el.maxLength >= 0 ? el.maxLength : null,
                        pattern: el.getAttribute('pattern') || null,
                        hasForLabel,
                        wrappedInLabel,
                        ariaLabel,
                        ariaLabelledBy,
                        hasProgrammaticLabel,
                    };
                });

            const unlabelledControls = controls.filter(c => !c.hasProgrammaticLabel);

            // Viewport overflow check
            const overflow = {
                innerWidth: window.innerWidth,
                scrollWidth: document.documentElement.scrollWidth,
                bodyScrollWidth: document.body ? document.body.scrollWidth : 0,
                hasHorizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
            };

            // Navigation timing
            const navEntries = performance.getEntriesByType('navigation');
            const nav = navEntries && navEntries.length > 0 ? navEntries[0] : null;
            const resources = performance.getEntriesByType('resource') || [];
            const timing = nav ? {
                ttfb_ms: Math.round(nav.responseStart - nav.requestStart),
                dom_interactive_ms: Math.round(nav.domInteractive),
                dom_content_loaded_ms: Math.round(nav.domContentLoadedEventEnd),
                load_event_ms: Math.round(nav.loadEventEnd),
                transfer_size_bytes: nav.transferSize || 0,
                resource_count: resources.length,
            } : {};

            // Header/footer presence
            const hasHeader = Boolean(document.querySelector('header'));
            const hasNav = Boolean(document.querySelector('nav'));
            const hasFooter = Boolean(document.querySelector('footer'));
            const bodyTextLength = (document.body?.innerText || '').trim().length;

            // Forms summary
            const forms = Array.from(document.querySelectorAll('form')).map(f => ({
                id: f.id || '',
                action: f.getAttribute('action') || '',
                method: (f.getAttribute('method') || 'get').toLowerCase(),
                noValidate: f.noValidate,
                controlCount: f.querySelectorAll('input, textarea, select').length,
            }));

            return {
                url: window.location.href,
                title,
                metaDesc,
                canonical,
                h1s,
                hasHeader,
                hasNav,
                hasFooter,
                bodyTextLength,
                mainCount: mains.length,
                nestedMainCount: nestedMains,
                imageCount: images.length,
                brokenImages,
                stillLoadingLazyImages,
                missingAltCount: missingAltImages.length,
                missingAltImages,
                anchorCount: anchors.length,
                anchors,
                anchorsWithButtons,
                buttonsWithAnchors,
                forms,
                controls,
                unlabelledControls,
                overflow,
                timing,
            };
        }"""
    )


def navigate_and_audit(
    page: Page,
    name: str,
    url: str,
    console_events: list[dict[str, Any]],
    failed_requests: list[dict[str, Any]],
    screenshot_name: str | None = None,
    full_page: bool = True,
    scroll_for_lazy: bool = False,
) -> dict[str, Any]:
    """Navigate cleanly, record console/network events, take optional screenshot, and return DOM audit."""
    page_console: list[dict[str, Any]] = []
    page_errors: list[str] = []
    page_failed: list[dict[str, Any]] = []

    def on_console(msg) -> None:
        if msg.type in {"error", "warning"}:
            entry = {
                "page": name,
                "url": page.url,
                "type": msg.type,
                "text": msg.text,
            }
            page_console.append(entry)
            console_events.append(entry)

    def on_pageerror(err) -> None:
        text = str(err)
        page_errors.append(text)
        console_events.append(
            {
                "page": name,
                "url": page.url,
                "type": "pageerror",
                "text": text,
            }
        )

    def on_request_failed(req) -> None:
        failure = req.failure
        entry = {
            "page": name,
            "url": req.url,
            "method": req.method,
            "resource_type": req.resource_type,
            "failure": failure,
        }
        page_failed.append(entry)
        failed_requests.append(entry)

    def on_response(resp) -> None:
        if resp.status >= 400:
            entry = {
                "page": name,
                "url": resp.url,
                "method": resp.request.method,
                "resource_type": resp.request.resource_type,
                "status": resp.status,
            }
            page_failed.append(entry)
            failed_requests.append(entry)

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)

    status = None
    error_msg = None
    try:
        resp = page.goto(url, wait_until="networkidle", timeout=30000)
        status = resp.status if resp else None
    except Exception:
        # Fallback if a long-polling request prevents networkidle
        try:
            resp = page.goto(url, wait_until="load", timeout=30000)
            status = resp.status if resp else None
            page.wait_for_timeout(1500)
        except Exception as exc:
            error_msg = str(exc)

    page.wait_for_timeout(600)

    if error_msg is None and scroll_for_lazy:
        try:
            page.evaluate(
                """async () => {
                    const maxY = Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);
                    const step = Math.max(300, Math.floor(window.innerHeight * 0.65));
                    for (let y = 0; y <= maxY; y += step) {
                        window.scrollTo(0, y);
                        await new Promise(r => setTimeout(r, 200));
                    }
                    const imgs = Array.from(document.querySelectorAll('img'));
                    for (const img of imgs) {
                        if (!img.complete || img.naturalWidth === 0) {
                            img.scrollIntoView({ behavior: 'instant', block: 'center' });
                            await new Promise(r => setTimeout(r, 300));
                        }
                    }
                    await Promise.all(imgs.map(img => {
                        if (img.complete && img.naturalWidth > 0) return Promise.resolve();
                        return new Promise(resolve => {
                            const t = setTimeout(resolve, 2500);
                            img.addEventListener('load', () => { clearTimeout(t); resolve(); }, { once: true });
                            img.addEventListener('error', () => { clearTimeout(t); resolve(); }, { once: true });
                        });
                    }));
                    window.scrollTo(0, 0);
                    await new Promise(r => setTimeout(r, 500));
                }"""
            )
        except Exception:
            pass

    dom = {}
    if error_msg is None:
        try:
            dom = collect_dom_audit(page)
        except Exception as exc:
            error_msg = f"DOM audit failed: {exc}"

    screenshot_path = None
    if screenshot_name and error_msg is None:
        dest = SCREENSHOTS_DIR / screenshot_name
        try:
            page.screenshot(path=str(dest), full_page=full_page, timeout=20000)
            screenshot_path = str(dest.relative_to(ROOT_DIR)).replace("\\", "/")
        except Exception:
            try:
                page.screenshot(path=str(dest), full_page=False, timeout=15000)
                screenshot_path = str(dest.relative_to(ROOT_DIR)).replace("\\", "/")
            except Exception:
                screenshot_path = None

    # Detach listeners to avoid duplicate events if page is reused
    page.remove_listener("console", on_console)
    page.remove_listener("pageerror", on_pageerror)
    page.remove_listener("requestfailed", on_request_failed)
    page.remove_listener("response", on_response)

    return {
        "name": name,
        "requested_url": url,
        "final_url": dom.get("url", page.url),
        "status": status,
        "error": error_msg,
        "screenshot": screenshot_path,
        "console_errors": [e for e in page_console if e["type"] == "error"],
        "console_warnings": [e for e in page_console if e["type"] == "warning"],
        "page_errors": page_errors,
        "failed_requests": page_failed,
        "dom": dom,
    }


@pytest.fixture(scope="session")
def audit_state() -> dict[str, Any]:
    return {
        "run_timestamp": datetime.now(timezone.utc).isoformat(),
        "browser_channel": None,
        "browser_version": None,
        "desktop_pages": {},
        "mobile_pages": {},
        "secondary_pages": {},
        "interactions": {},
        "console_events": [],
        "failed_requests": [],
        "blocked_mutating_requests": [],
    }


@pytest.fixture(scope="session")
def browser_session(audit_state: dict[str, Any]):
    with sync_playwright() as p:
        try:
            browser: Browser = p.chromium.launch(channel="chrome", headless=True)
            audit_state["browser_channel"] = "chrome"
        except Exception:
            browser = p.chromium.launch(headless=True)
            audit_state["browser_channel"] = "chromium"
        audit_state["browser_version"] = browser.version
        yield browser
        browser.close()

    # Persist collected evidence at end of session
    raw_path = REPORTS_DIR / "raw_audit_data.json"
    raw_path.write_text(json.dumps(audit_state, indent=2), encoding="utf-8")

    console_path = LOGS_DIR / "console_events.json"
    console_path.write_text(
        json.dumps(
            {
                "run_timestamp": audit_state["run_timestamp"],
                "browser_channel": audit_state["browser_channel"],
                "browser_version": audit_state["browser_version"],
                "console_events": audit_state["console_events"],
                "failed_requests": audit_state["failed_requests"],
                "blocked_mutating_requests": audit_state["blocked_mutating_requests"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # Save human-readable console log
    log_lines = [
        f"Cynbit Website Quality Audit - Console & Network Log",
        f"Run Timestamp: {audit_state['run_timestamp']}",
        f"Browser: {audit_state['browser_channel']} {audit_state['browser_version']}",
        f"Total Console Events (warnings/errors/pageerrors): {len(audit_state['console_events'])}",
        f"Total Failed/HTTP>=400 Requests: {len(audit_state['failed_requests'])}",
        f"Total Blocked Mutating Requests (Safety Guard): {len(audit_state['blocked_mutating_requests'])}",
        "-" * 70,
    ]
    for ev in audit_state["console_events"]:
        log_lines.append(f"[{ev['type'].upper()}] ({ev['page']}) {ev['url']} -> {ev['text']}")
    for fr in audit_state["failed_requests"]:
        log_lines.append(
            f"[NET] ({fr['page']}) {fr.get('method')} {fr.get('status', fr.get('failure'))} {fr['url']}"
        )
    for br in audit_state["blocked_mutating_requests"]:
        log_lines.append(f"[SAFETY-BLOCKED] {br['method']} {br['url']} ({br['reason']})")
    (LOGS_DIR / "console_events.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    # Save performance timing results (JSON + CSV)
    perf_rows = []
    for scope_key in ("desktop_pages", "mobile_pages", "secondary_pages"):
        for page_name, pdata in audit_state[scope_key].items():
            timing = pdata.get("dom", {}).get("timing", {})
            if timing:
                perf_rows.append(
                    {
                        "viewport_group": scope_key,
                        "page": page_name,
                        "url": pdata.get("final_url", pdata.get("requested_url")),
                        "status": pdata.get("status"),
                        **timing,
                    }
                )
    (PERF_DIR / "page_timings.json").write_text(json.dumps(perf_rows, indent=2), encoding="utf-8")
    if perf_rows:
        fieldnames = list(perf_rows[0].keys())
        with (PERF_DIR / "page_timings.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(perf_rows)


@pytest.fixture(scope="session")
def desktop_context(browser_session: Browser, audit_state: dict[str, Any]):
    context = browser_session.new_context(
        viewport=DESKTOP_VIEWPORT,
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
    )
    install_safety_guard(context, audit_state["blocked_mutating_requests"])
    yield context
    context.close()


@pytest.fixture(scope="session")
def mobile_context(browser_session: Browser, audit_state: dict[str, Any]):
    context = browser_session.new_context(
        viewport=MOBILE_VIEWPORT,
        is_mobile=True,
        has_touch=True,
        user_agent=(
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
        ),
    )
    install_safety_guard(context, audit_state["blocked_mutating_requests"])
    yield context
    context.close()


@pytest.fixture(scope="session")
def desktop_audit(desktop_context: BrowserContext, audit_state: dict[str, Any]) -> dict[str, Any]:
    """Visit each core page once at 1440x900 desktop viewport."""
    page = desktop_context.new_page()
    for name, url in CORE_PAGES.items():
        data = navigate_and_audit(
            page,
            name=name,
            url=url,
            console_events=audit_state["console_events"],
            failed_requests=audit_state["failed_requests"],
            screenshot_name=f"desktop_{name}.png",
            full_page=True,
            scroll_for_lazy=True,
        )
        audit_state["desktop_pages"][name] = data
    page.close()
    return audit_state["desktop_pages"]


@pytest.fixture(scope="session")
def secondary_audit(
    desktop_context: BrowserContext,
    desktop_audit: dict[str, Any],
    audit_state: dict[str, Any],
) -> dict[str, Any]:
    """Discover and inspect up to 5 relevant secondary public pages linked from Home/Contact nav & footer."""
    keywords = {
        "about": ["about"],
        "blog": ["blog", "insights", "articles"],
        "products": ["product"],
        "privacy": ["privacy"],
        "terms": ["terms", "condition"],
    }
    discovered: dict[str, str] = {}
    home_anchors = desktop_audit.get("home", {}).get("dom", {}).get("anchors", [])
    for a in home_anchors:
        resolved = a.get("resolvedHref") or ""
        if not resolved or not resolved.startswith(BASE_URL):
            continue
        path = urlparse(resolved).path.rstrip("/")
        if not path or resolved.rstrip("/") in {u.rstrip("/") for u in CORE_PAGES.values()}:
            continue
        label = f"{a.get('text', '')} {path}".lower()
        for key, kw_list in keywords.items():
            if key not in discovered and any(kw in label for kw in kw_list):
                discovered[key] = resolved

    page = desktop_context.new_page()
    for key, url in discovered.items():
        data = navigate_and_audit(
            page,
            name=key,
            url=url,
            console_events=audit_state["console_events"],
            failed_requests=audit_state["failed_requests"],
            screenshot_name=f"desktop_sec_{key}.png",
            full_page=False,
        )
        audit_state["secondary_pages"][key] = data
    page.close()
    return audit_state["secondary_pages"]


@pytest.fixture(scope="session")
def mobile_audit(mobile_context: BrowserContext, audit_state: dict[str, Any]) -> dict[str, Any]:
    """Visit each core page once at 390x844 mobile viewport."""
    page = mobile_context.new_page()
    for name, url in CORE_PAGES.items():
        data = navigate_and_audit(
            page,
            name=name,
            url=url,
            console_events=audit_state["console_events"],
            failed_requests=audit_state["failed_requests"],
            screenshot_name=f"mobile_{name}.png",
            full_page=False,
        )
        audit_state["mobile_pages"][name] = data
    page.close()
    return audit_state["mobile_pages"]
