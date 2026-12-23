"""Phase 2: Careers & BitElevate flows, images, console/network errors, responsiveness, and timing."""

import pytest

from tests.conftest import BASE_URL, CORE_PAGES, SCREENSHOTS_DIR


@pytest.mark.flows
def test_careers_page_listings_and_apply_cta_inspection(desktop_context, audit_state):
    page = desktop_context.new_page()
    try:
        page.goto(f"{BASE_URL}/careers", wait_until="load", timeout=30000)
        page.wait_for_timeout(1200)
        info = page.evaluate(
            """() => {
                const links = Array.from(document.querySelectorAll('a, button')).map(el => ({
                    tag: el.tagName.toLowerCase(),
                    text: (el.innerText || '').trim().replace(/\\s+/g, ' '),
                    href: el.getAttribute('href') || '',
                })).filter(x => x.text.length > 0 && /apply|role|intern|job|open|career|view|join/i.test(x.text + ' ' + x.href));
                return {
                    title: document.title,
                    relevantCTACount: links.length,
                    sampleCTAs: links.slice(0, 12),
                };
            }"""
        )
        audit_state["interactions"]["careers_inspection"] = info
        assert info["relevantCTACount"] >= 1, "No role/application CTAs found on Careers page"
    finally:
        page.close()


@pytest.mark.flows
@pytest.mark.skip(
    reason="Not Tested per safety boundary: real job application submission is prohibited on live third-party site."
)
def test_careers_application_submission():
    pass


@pytest.mark.flows
def test_bitelevate_page_program_ctas_inspection(desktop_context, audit_state):
    page = desktop_context.new_page()
    try:
        page.goto(f"{BASE_URL}/bitelevate", wait_until="load", timeout=30000)
        page.wait_for_timeout(1200)
        info = page.evaluate(
            """() => {
                const links = Array.from(document.querySelectorAll('a, button')).map(el => ({
                    tag: el.tagName.toLowerCase(),
                    text: (el.innerText || '').trim().replace(/\\s+/g, ' '),
                    href: el.getAttribute('href') || '',
                })).filter(x => x.text.length > 0 && /enroll|register|join|apply|program|course|learn|start|cohort|explore/i.test(x.text + ' ' + x.href));
                return {
                    title: document.title,
                    relevantCTACount: links.length,
                    sampleCTAs: links.slice(0, 12),
                };
            }"""
        )
        audit_state["interactions"]["bitelevate_inspection"] = info
        assert info["relevantCTACount"] >= 1, "No program/enrollment CTAs found on BitElevate page"
    finally:
        page.close()


@pytest.mark.flows
@pytest.mark.skip(
    reason="Not Tested per safety boundary: real BitElevate enrollment/payment submission is prohibited."
)
def test_bitelevate_enrollment_submission():
    pass


@pytest.mark.media
@pytest.mark.parametrize("page_name", list(CORE_PAGES.keys()))
def test_no_broken_images_on_core_pages(desktop_audit, page_name):
    data = desktop_audit[page_name]
    broken = data["dom"]["brokenImages"]
    http_img_errs = [
        fr for fr in data["failed_requests"]
        if fr.get("resource_type") == "image"
    ]
    assert len(broken) == 0 and len(http_img_errs) == 0, (
        f"Broken images on {page_name}: dom_broken={broken}, http_errors={http_img_errs}"
    )


@pytest.mark.media
def test_no_console_errors_or_page_errors(desktop_audit):
    errors = []
    for name, data in desktop_audit.items():
        for e in data["console_errors"]:
            errors.append(f"{name} [console.error]: {e['text']}")
        for e in data["page_errors"]:
            errors.append(f"{name} [pageerror]: {e}")
    assert not errors, f"Console/page errors detected across core pages: {errors}"


@pytest.mark.media
def test_no_failed_network_requests_or_http_errors(desktop_audit):
    failures = []
    for name, data in desktop_audit.items():
        for fr in data["failed_requests"]:
            failures.append(f"{name}: {fr.get('method')} {fr.get('status', fr.get('failure'))} {fr['url']}")
    assert not failures, f"Failed/HTTP>=400 requests detected: {failures}"


@pytest.mark.responsive
@pytest.mark.parametrize("page_name", list(CORE_PAGES.keys()))
def test_desktop_no_horizontal_overflow(desktop_audit, page_name):
    ov = desktop_audit[page_name]["dom"]["overflow"]
    assert not ov["hasHorizontalOverflow"], (
        f"Desktop horizontal overflow on {page_name}: scrollWidth={ov['scrollWidth']} > innerWidth={ov['innerWidth']}"
    )


@pytest.mark.responsive
@pytest.mark.parametrize("page_name", list(CORE_PAGES.keys()))
def test_mobile_no_horizontal_overflow(mobile_audit, page_name):
    ov = mobile_audit[page_name]["dom"]["overflow"]
    assert not ov["hasHorizontalOverflow"], (
        f"Mobile horizontal overflow on {page_name}: scrollWidth={ov['scrollWidth']} > innerWidth={ov['innerWidth']}"
    )


@pytest.mark.perf
def test_initial_load_timings_recorded(desktop_audit):
    missing = [name for name, data in desktop_audit.items() if not data["dom"].get("timing")]
    assert not missing, f"Missing navigation timing metrics for: {missing}"
