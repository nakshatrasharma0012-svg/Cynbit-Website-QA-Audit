"""Phase 2: Contact form constraints, client-side validation (non-destructive), and accessibility verification."""

import pytest

from tests.conftest import BASE_URL, SCREENSHOTS_DIR


@pytest.mark.forms
def test_contact_form_present_and_controls_inspected(desktop_audit, audit_state):
    dom = desktop_audit["contact"]["dom"]
    assert len(dom["forms"]) >= 1, "No <form> element found on Contact page"
    assert len(dom["controls"]) >= 1, "No visible form controls found on Contact page"
    audit_state["interactions"]["contact_form_summary"] = {
        "forms": dom["forms"],
        "control_count": len(dom["controls"]),
        "controls": dom["controls"],
    }


@pytest.mark.forms
def test_contact_form_client_side_validation_empty_and_invalid_email(desktop_context, audit_state):
    """Test client-side validation safely: network safety guard blocks any POST/PUT/PATCH/DELETE."""
    page = desktop_context.new_page()
    try:
        page.goto(f"{BASE_URL}/contact", wait_until="load", timeout=30000)
        page.wait_for_timeout(1200)

        form_check = page.evaluate(
            """() => {
                const form = document.querySelector('form');
                if (!form) return { found: false };
                const controls = Array.from(form.querySelectorAll('input, textarea, select')).filter(el => {
                    const t = (el.getAttribute('type') || '').toLowerCase();
                    return t !== 'hidden' && t !== 'submit' && t !== 'button';
                });
                const email = controls.find(c => (c.getAttribute('type') || '').toLowerCase() === 'email' || (c.name || '').toLowerCase().includes('email') || (c.placeholder || '').toLowerCase().includes('email'));
                const requiredFields = controls.filter(c => c.required || c.getAttribute('aria-required') === 'true');
                const initialValid = form.checkValidity();

                let emailInvalidMessage = '';
                let emailValidWithBadInput = null;
                if (email) {
                    const prev = email.value;
                    email.value = 'not-an-email';
                    emailValidWithBadInput = email.checkValidity();
                    emailInvalidMessage = email.validationMessage || '';
                    email.value = prev;
                }

                return {
                    found: true,
                    noValidate: form.noValidate,
                    controlCount: controls.length,
                    requiredCount: requiredFields.length,
                    initialFormValid: initialValid,
                    emailFound: Boolean(email),
                    emailValidWithBadInput,
                    emailInvalidMessage,
                    invalidControlsOnEmpty: controls.filter(c => !c.checkValidity()).map(c => ({
                        tag: c.tagName.toLowerCase(),
                        type: c.getAttribute('type') || '',
                        name: c.getAttribute('name') || '',
                        placeholder: c.getAttribute('placeholder') || '',
                        validationMessage: c.validationMessage || '',
                    })),
                };
            }"""
        )
        audit_state["interactions"]["contact_client_validation"] = form_check
        page.screenshot(path=str(SCREENSHOTS_DIR / "desktop_contact_form.png"), full_page=False)
        assert form_check["found"], "Contact form not found"
        assert form_check["requiredCount"] > 0, "No required constraints found on contact form controls"
        assert form_check["initialFormValid"] is False, "Empty contact form should not pass HTML5 validity"
        if form_check["emailFound"]:
            assert form_check["emailValidWithBadInput"] is False, (
                "Email input accepted invalid address 'not-an-email'"
            )
    finally:
        page.close()


@pytest.mark.forms
@pytest.mark.skip(
    reason="Not Tested per safety boundary: real contact enquiry submission is prohibited on live third-party site."
)
def test_contact_form_end_to_end_submission():
    pass


@pytest.mark.accessibility
def test_verify_contact_unlabelled_form_controls(desktop_audit):
    """Independently verify prior DOM observation: Contact form controls lacking programmatic labels."""
    dom = desktop_audit["contact"]["dom"]
    unlabelled = dom["unlabelledControls"]
    assert len(unlabelled) == 0, (
        f"Structural accessibility finding confirmed: {len(unlabelled)} form controls lack "
        f"programmatically associated labels (<label for>, wrapping <label>, aria-label, or aria-labelledby): "
        f"{[{k: c[k] for k in ('tag', 'type', 'name', 'placeholder')} for c in unlabelled]}"
    )


@pytest.mark.accessibility
def test_verify_contact_nested_main_landmarks(desktop_audit):
    """Independently verify prior DOM observation: nested <main> landmarks on Contact page."""
    dom = desktop_audit["contact"]["dom"]
    assert dom["nestedMainCount"] == 0, (
        f"Structural accessibility finding confirmed: {dom['mainCount']} <main> landmarks found, "
        f"with {dom['nestedMainCount']} nested inside another <main>."
    )


@pytest.mark.accessibility
def test_verify_contact_nested_interactive_anchor_buttons(desktop_audit):
    """Independently verify prior DOM observation: <a> elements containing nested <button> elements."""
    dom = desktop_audit["contact"]["dom"]
    nested = dom["anchorsWithButtons"]
    assert len(nested) == 0, (
        f"Structural HTML/accessibility finding confirmed: {len(nested)} <a> elements contain nested <button>: {nested}"
    )


@pytest.mark.accessibility
def test_verify_nested_main_landmarks_all_core_pages(desktop_audit):
    affected = {
        name: {"mainCount": data["dom"]["mainCount"], "nestedMainCount": data["dom"]["nestedMainCount"]}
        for name, data in desktop_audit.items()
        if data["dom"]["nestedMainCount"] > 0
    }
    assert not affected, f"Nested <main> landmarks found across core pages: {affected}"


@pytest.mark.accessibility
def test_verify_nested_anchor_buttons_all_core_pages(desktop_audit):
    affected = {
        name: len(data["dom"]["anchorsWithButtons"])
        for name, data in desktop_audit.items()
        if len(data["dom"]["anchorsWithButtons"]) > 0
    }
    assert not affected, f"Anchor-wrapping-button patterns found across core pages: {affected}"


@pytest.mark.accessibility
def test_images_have_alt_attributes_on_core_pages(desktop_audit):
    missing = {
        name: data["dom"]["missingAltCount"]
        for name, data in desktop_audit.items()
        if data["dom"]["missingAltCount"] > 0
    }
    assert not missing, f"Images missing alt text found across core pages: {missing}"
