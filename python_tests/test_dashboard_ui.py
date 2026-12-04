"""Real browser tests for the dashboard, using Playwright.

Unlike test_dashboard_routes.py, these actually open the page in a real
(headless) browser, click the real buttons, and check what the DOM shows -
testing the HTML/JS itself, not just the Flask routes behind it.
"""

import re

import pytest

from playwright.sync_api import expect


def test_page_loads_with_all_three_sections(page, dashboard_server):
    """
    Priority: P1 - confirms the page actually renders its layout.

    Entry: load the dashboard's real root page in a real browser.

    Exit: the Program, Database, and Tests section headings are all
    visible on the page.
    """
    page.goto(dashboard_server)

    expect(page.get_by_text("Program", exact=True)).to_be_visible()
    expect(page.get_by_text("Database", exact=True)).to_be_visible()
    expect(page.get_by_text("Tests", exact=True)).to_be_visible()


def test_clicking_fuel_check_shows_ran_ok(page, dashboard_server):
    """
    Priority: P0 - proves a module button actually works end to end: real
    click, real fetch, real backend call, real DOM update.

    Entry: load the dashboard, click the "Fuel" check button.

    Exit: the program status badge updates to show the fuel check ran
    successfully, and the real output text appears in the output panel.
    """
    page.goto(dashboard_server)

    page.locator('button[data-module="fuel"]').click()

    status = page.locator("#program-status")
    expect(status).to_contain_text("RAN OK", timeout=15000)
    expect(page.locator("#program-output")).to_contain_text("Fuel check: PASS")


def test_clicking_full_mission_populates_database_table(page, dashboard_server):
    """
    Priority: P0 - proves the whole chain works together: running the
    mission through the real UI actually ends up populating the real
    database table shown on the same page.

    Entry: load the dashboard, click "Full Mission".

    Exit: the program status badge shows success, and the database
    section's row count updates to show real rows (not "0 rows" or the
    "no telemetry.db yet" message).
    """
    page.goto(dashboard_server)

    page.locator('button[data-module="full"]').click()

    status = page.locator("#program-status")
    expect(status).to_contain_text("RAN OK", timeout=15000)

    row_count = page.locator("#db-row-count")
    expect(row_count).to_be_visible(timeout=15000)
    expect(row_count).to_contain_text("rows")
    expect(row_count).to_have_text(re.compile(r"^[1-9][0-9]* rows$"))

    expect(page.locator("#db-output table")).to_be_visible()

    expect(page.locator("#db-output th")).to_have_text(["id", "state", "x (m)", "y (m)", "deployed"])
    expect(page.locator("#db-output tbody tr").last.locator("td")).to_have_text(
        [re.compile(r"\d+"), "PayloadReleased", "30", "40", "true"]
    )
    expect(page.locator("#flight-status")).to_have_text("PayloadReleased")
    expect(page.locator("#flight-position")).to_have_text("(30, 40) m")
    expect(page.locator("#flight-distance")).to_have_text("50 m")
    expect(page.locator("#flight-marker")).to_have_attribute("data-x", "30")
    expect(page.locator("#flight-marker")).to_have_attribute("data-y", "40")


def test_flight_path_shows_only_latest_mission(page, dashboard_server):
    """P1: mixed historical runs render only the latest route, including negative coordinates."""
    rows = [
        {"id": 1, "state": "Idle", "x": 0, "y": 0, "deployed": "false"},
        {"id": 2, "state": "PayloadReleased", "x": 30, "y": 40, "deployed": "true"},
        {"id": 3, "state": "Idle", "x": 0, "y": 0, "deployed": "false"},
        {"id": 4, "state": "Flying", "x": -1.5, "y": -2, "deployed": "false"},
        {"id": 5, "state": "PayloadReleased", "x": -3, "y": -4, "deployed": "true"},
    ]
    page.route("**/db/telemetry", lambda route: route.fulfill(json={"ok": True, "rows": rows}))
    page.goto(dashboard_server)
    expect(page.locator("#flight-position")).to_have_text("(-3, -4) m")
    expect(page.locator("#flight-distance")).to_have_text("5 m")
    expect(page.locator("#flight-destination")).to_have_text("(-3, -4) m")
    expect(page.locator("#flight-chart")).to_be_visible()


def test_flight_path_clears_when_database_becomes_empty(page, dashboard_server):
    """P1: refreshing an empty database clears a previously displayed route."""
    rows = [{"id": 1, "state": "PayloadReleased", "x": 0, "y": 0, "deployed": "true"}]
    page.route("**/db/telemetry", lambda route: route.fulfill(json={"ok": True, "rows": rows}))
    page.goto(dashboard_server)
    expect(page.locator("#flight-chart")).to_be_visible()
    rows.clear()
    page.locator("#db-refresh").click()
    expect(page.locator("#flight-chart")).to_be_hidden()
    expect(page.locator("#flight-position")).to_have_text("—")
    expect(page.locator("#flight-empty")).to_be_visible()


def test_flight_path_does_not_claim_arrival_after_failure(page, dashboard_server):
    """P0: a failed latest run must not show the earlier mission's destination as reached."""
    rows = [
        {"id": 1, "state": "Idle", "x": 0, "y": 0, "deployed": "false"},
        {"id": 2, "state": "PayloadReleased", "x": 30, "y": 40, "deployed": "true"},
        {"id": 3, "state": "Idle", "x": 0, "y": 0, "deployed": "false"},
        {"id": 4, "state": "Failed", "x": 0, "y": 0, "deployed": "false"},
    ]
    page.route("**/db/telemetry", lambda route: route.fulfill(json={"ok": True, "rows": rows}))
    page.goto(dashboard_server)
    expect(page.locator("#flight-status")).to_have_text("Failed")
    expect(page.locator("#flight-destination")).to_have_text("Not reached")
    expect(page.locator("#flight-distance")).to_have_text("0 m")


@pytest.mark.parametrize("module, failure", [
    ("fuel", "Fuel check: FAIL"),
    ("diagnostics", "Z-BAT diagnostics check: FAIL"),
    ("power", "Power check: FAIL"),
    ("navigation", "Navigation check: FAIL"),
    ("communications", "Communications check: FAIL"),
    ("preparation", "Preparation: FAIL"),
    ("deployment", "Deployment readiness: FAIL"),
    ("flight", "Invalid destination:"),
    ("full", "Aborting launch."),
])
def test_negative_buttons_show_expected_real_failure(page, dashboard_server, module, failure):
    """P0: each negative button runs the real failing check and renders its exit code."""
    page.goto(dashboard_server)
    page.locator(f'button[data-negative-check="{module}"]').click()
    expect(page.locator("#program-status")).to_have_text(f"{module}: FAILED (expected)", timeout=15000)
    expect(page.locator("#program-status")).to_have_class("status fail")
    expect(page.locator("#program-output")).to_contain_text(failure)
    expect(page.locator("#program-output")).to_contain_text("Exit code: 1")
    expect(page.locator(f'button[data-negative-check="{module}"]')).to_be_enabled()
    if module == "full":
        expect(page.locator("#flight-source")).to_have_text("Negative full mission (isolated)")
        expect(page.locator("#flight-status")).to_have_text("Failed")
        expect(page.locator("#flight-status")).to_have_class("status fail")
        expect(page.locator("#flight-destination")).to_have_text("Not reached")
    else:
        expect(page.locator("#flight-source")).to_have_text("Previous full mission")
        expect(page.locator("#flight-context")).to_contain_text("not the " + module + " negative test")


def test_negative_test_highlights_unexpected_pass(page, dashboard_server):
    """P0: a negative scenario that succeeds must be flagged as an unexpected pass."""
    page.route("**/run/negative/fuel", lambda route: route.fulfill(json={
        "ok": True, "returncode": 0, "stage": "run", "expected_failure": False,
        "output": "Fuel check: PASS", "injected_fault": "fuelLevel=0",
    }))
    page.goto(dashboard_server)
    page.locator('button[data-negative-check="fuel"]').click()
    expect(page.locator("#program-status")).to_have_text("fuel: UNEXPECTED PASS")
    expect(page.locator("#program-status")).to_have_class("status fail")


def test_negative_full_mission_plot_refresh_restores_saved_success(page, dashboard_server):
    """P0: negative full mission shows its failed telemetry; Refresh restores the saved mission."""
    page.goto(dashboard_server)
    page.locator('button[data-module="full"]').click()
    expect(page.locator("#program-status")).to_have_text("full: RAN OK", timeout=15000)
    expect(page.locator("#flight-status")).to_have_text("PayloadReleased")
    page.locator('button[data-negative-check="full"]').click()
    expect(page.locator("#program-status")).to_have_text("full: FAILED (expected)", timeout=15000)
    expect(page.locator("#flight-source")).to_have_text("Negative full mission (isolated)")
    expect(page.locator("#flight-status")).to_have_text("Failed")
    page.locator("#db-refresh").click()
    expect(page.locator("#flight-source")).to_have_text("Latest full mission")
    expect(page.locator("#flight-status")).to_have_text("PayloadReleased")
    expect(page.locator("#flight-position")).to_have_text("(30, 40) m")
    expect(page.locator("#flight-context")).to_be_hidden()


@pytest.mark.parametrize("suite, expected_code, failure", [
    ("cpp", 8, "[  FAILED  ] FailureDemo.EmptyFuelPassesIntentionally"),
    ("python", 1, "AssertionError: Intentional failure demo:"),
])
def test_suite_failure_demo_button_shows_expected_failure(page, dashboard_server, suite, expected_code, failure):
    """P1: each suite's failure button shows the real assertion, runner exit code, and red expected-failure badge."""
    page.goto(dashboard_server)
    page.locator(f"#{suite}-fail").click()
    expect(page.locator(f"#{suite}-status")).to_have_text("FAILED (expected)", timeout=30000)
    expect(page.locator(f"#{suite}-status")).to_have_class("status fail")
    expect(page.locator(f"#{suite}-output")).to_contain_text(failure)
    expect(page.locator(f"#{suite}-output")).to_contain_text(f"Exit code: {expected_code}")
    expect(page.locator(f"#{suite}-fail")).to_be_enabled()
    expect(page.locator(f"#{suite}-run")).to_be_enabled()
