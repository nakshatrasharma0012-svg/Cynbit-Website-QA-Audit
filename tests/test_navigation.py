"""Phase 2: Navigation, dropdown menus, internal links, CTAs, footer links, and mobile menu."""

import pytest

from tests.conftest import BASE_URL, SCREENSHOTS_DIR


@pytest.mark.nav
def test_home_header_and_footer_navigation_present(desktop_audit):
    dom = desktop_audit["home"]["dom"]
    assert dom["hasHeader"] or dom["hasNav"], "Home page is missing header/nav landmark"
    assert dom["hasFooter"], "Home page is missing footer landmark"
    nav_links = [a for a in dom["anchors"] if a["inHeader"] and a["href"]]
    footer_links = [a for a in dom["anchors"] if a["inFooter"] and a["href"]]
    assert len(nav_links) >= 4, f"Expected >=4 header/nav links, found {len(nav_links)}"
    assert len(footer_links) >= 3, f"Expected >=3 footer links, found {len(footer_links)}"


@pytest.mark.nav
def test_header_nav_reaches_core_routes(desktop_audit):
    dom = desktop_audit["home"]["dom"]
    hrefs = {(a.get("resolvedHref") or "").rstrip("/").lower() for a in dom["anchors"] if a["inHeader"]}
    expected_paths = ["/services", "/careers", "/bitelevate", "/contact"]
    missing = [p for p in expected_paths if not any(h.endswith(p) for h in hrefs)]
    assert not missing, f"Header navigation is missing links to core routes: {missing}"


@pytest.mark.nav
def test_no_empty_or_placeholder_links_on_core_pages(desktop_audit):
    issues = []
    for name, data in desktop_audit.items():
        for a in data["dom"]["anchors"]:
            href = (a.get("href") or "").strip()
            if a["visible"] and (href == "" or href == "#"):
                issues.append(f"{name}: text='{a['text'][:40]}' href='{href}'")
    assert not issues, f"Visible placeholder/empty links found: {issues}"


@pytest.mark.nav
def test_home_dropdown_or_menu_interaction(desktop_context, audit_state):
    page = desktop_context.new_page()
    try:
        page.goto(f"{BASE_URL}/", wait_until="load", timeout=30000)
        page.wait_for_timeout(1200)
        dropdown_triggers = page.evaluate(
            """() => {
                const els = Array.from(document.querySelectorAll('header button, nav button, [aria-haspopup="true"], [aria-expanded]'));
                return els.map(el => ({
                    tag: el.tagName.toLowerCase(),
                    text: (el.innerText || '').trim(),
                    ariaExpanded: el.getAttribute('aria-expanded'),
                    ariaHasPopup: el.getAttribute('aria-haspopup'),
                    visible: el.getBoundingClientRect().width > 0 && el.getBoundingClientRect().height > 0,
                }));
            }"""
        )
        visible_triggers = [t for t in dropdown_triggers if t["visible"]]
        audit_state["interactions"]["desktop_dropdown_triggers"] = visible_triggers
        if not visible_triggers:
            pytest.skip("No visible dropdown/menu triggers present in desktop header")
        # Interact with the first visible trigger and record aria-expanded change
        first = visible_triggers[0]
        btn = page.locator("header button, nav button, [aria-haspopup='true'], [aria-expanded]").first
        before = btn.get_attribute("aria-expanded")
        btn.hover()
        page.wait_for_timeout(300)
        btn.click(timeout=5000)
        page.wait_for_timeout(400)
        after = btn.get_attribute("aria-expanded")
        audit_state["interactions"]["desktop_dropdown_test"] = {
            "trigger": first,
            "aria_expanded_before": before,
            "aria_expanded_after": after,
        }
        page.screenshot(path=str(SCREENSHOTS_DIR / "desktop_home_nav_interaction.png"), full_page=False)
    finally:
        page.close()


@pytest.mark.nav
def test_footer_links_integrity_on_home(desktop_audit):
    dom = desktop_audit["home"]["dom"]
    footer_links = [a for a in dom["anchors"] if a["inFooter"]]
    broken = [
        a for a in footer_links
        if not (a.get("href") or "").strip() or (a.get("href") or "").strip() == "#"
    ]
    assert not broken, f"Footer contains empty/placeholder links: {broken}"


@pytest.mark.nav
def test_mobile_menu_toggle_present_and_interactive(mobile_context, audit_state):
    page = mobile_context.new_page()
    try:
        page.goto(f"{BASE_URL}/", wait_until="load", timeout=30000)
        page.wait_for_timeout(1200)
        buttons = page.evaluate(
            """() => Array.from(document.querySelectorAll('header button, nav button'))
                .map(b => ({
                    text: (b.innerText || '').trim(),
                    ariaLabel: b.getAttribute('aria-label') || '',
                    ariaExpanded: b.getAttribute('aria-expanded'),
                    visible: b.getBoundingClientRect().width > 0 && b.getBoundingClientRect().height > 0,
                }))"""
        )
        visible_btns = [b for b in buttons if b["visible"]]
        audit_state["interactions"]["mobile_header_buttons"] = visible_btns
        assert len(visible_btns) >= 1, "No visible mobile menu button found in header at 390x844"
        menu_btn = page.locator("header button:visible, nav button:visible").first
        menu_btn.click(timeout=5000)
        page.wait_for_timeout(500)
        page.screenshot(path=str(SCREENSHOTS_DIR / "mobile_home_menu_open.png"), full_page=False)
        expanded_after = menu_btn.get_attribute("aria-expanded")
        audit_state["interactions"]["mobile_menu_expanded_after"] = expanded_after
    finally:
        page.close()


@pytest.mark.nav
def test_internal_links_clickable_without_javascript_void(desktop_audit):
    js_void = []
    for name, data in desktop_audit.items():
        for a in data["dom"]["anchors"]:
            href = (a.get("href") or "").strip().lower()
            if href.startswith("javascript:"):
                js_void.append(f"{name}: text='{a['text']}' href='{href}'")
    assert not js_void, f"Links using javascript: pseudo-protocol found: {js_void}"
