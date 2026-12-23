"""Phase 2: Core public page availability, titles, landmarks, and secondary linked pages."""

import pytest

from tests.conftest import CORE_PAGES


@pytest.mark.core
@pytest.mark.parametrize("page_name", list(CORE_PAGES.keys()))
def test_core_page_loads_successfully(desktop_audit, page_name):
    data = desktop_audit[page_name]
    assert data["error"] is None, f"Failed to load {page_name}: {data['error']}"
    assert data["status"] is not None and data["status"] < 400, (
        f"Unexpected HTTP status for {page_name}: {data['status']}"
    )
    assert data["dom"]["bodyTextLength"] > 50, f"{page_name} rendered very little text content"


@pytest.mark.core
@pytest.mark.parametrize("page_name", list(CORE_PAGES.keys()))
def test_core_page_has_title_and_h1(desktop_audit, page_name):
    dom = desktop_audit[page_name]["dom"]
    assert dom["title"].strip(), f"{page_name} is missing a <title>"
    assert len(dom["h1s"]) >= 1, f"{page_name} is missing a visible <h1> heading"


@pytest.mark.core
def test_core_pages_have_unique_titles(desktop_audit):
    titles = {name: data["dom"]["title"].strip() for name, data in desktop_audit.items()}
    unique_titles = set(titles.values())
    assert len(unique_titles) == len(titles), f"Duplicate page titles detected: {titles}"


@pytest.mark.core
@pytest.mark.parametrize("page_name", list(CORE_PAGES.keys()))
def test_core_page_meta_description_present(desktop_audit, page_name):
    dom = desktop_audit[page_name]["dom"]
    assert dom["metaDesc"].strip(), f"{page_name} is missing a meta description"


@pytest.mark.core
def test_secondary_linked_pages_availability(secondary_audit):
    assert len(secondary_audit) > 0, "No secondary pages discovered from visible Home links"
    failures = []
    for key, data in secondary_audit.items():
        if data["error"] or (data["status"] is None or data["status"] >= 400):
            failures.append(f"{key} ({data['requested_url']}): status={data['status']}, error={data['error']}")
    assert not failures, f"Secondary page load failures: {failures}"


@pytest.mark.core
def test_secondary_pages_have_titles(secondary_audit):
    missing = [key for key, data in secondary_audit.items() if not data.get("dom", {}).get("title", "").strip()]
    assert not missing, f"Secondary pages missing <title>: {missing}"
