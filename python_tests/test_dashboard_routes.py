"""Backend route tests for the dashboard's Flask app.

These hit the real Flask routes in-process via Flask's test client - no
browser, no real HTTP server. They check the dashboard's own logic (status
codes, JSON shape, module validation, database reads), separate from
whether the HTML/JS actually renders correctly (see test_dashboard_ui.py
for that).
"""

import pathlib

import pytest

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
TELEMETRY_DB = PROJECT_ROOT / "telemetry.db"

ALL_MODULES_AND_EXPECTED_PASS_TEXT = [
    ("fuel", "Fuel check: PASS"),
    ("diagnostics", "Z-BAT diagnostics check: PASS"),
    ("power", "Power check: PASS"),
    ("navigation", "Navigation check: PASS"),
    ("communications", "Communications check: PASS"),
    ("preparation", "Preparation: PASS"),
    ("deployment", "Deployment readiness: PASS"),
    ("flight", "Reached destination coordinates."),
]


def test_index_returns_dashboard_page(flask_client):
    """
    Priority: P1 - confirms the page itself actually loads.

    Entry: a fresh GET to /.

    Exit: status 200, and the page title text is present in the body.
    """
    response = flask_client.get("/")

    assert response.status_code == 200
    assert b"Drone Test Dashboard" in response.data


@pytest.mark.parametrize("module, expected_text", ALL_MODULES_AND_EXPECTED_PASS_TEXT)
def test_run_program_each_module_succeeds(flask_client, module, expected_text):
    """
    Priority: P0 - proves every module the dashboard can run actually
    works, not just the one or two that happened to get tested first. All
    8 buttons in the UI are backed by this same route - without this, a
    typo in any one of main.cpp's module-dispatch branches would ship
    silently.

    Entry: POST /run/program/<module> for each of the 8 valid modules,
    against the real, committed mission.cfg (every check passes there).

    Exit: status 200, ok is true, and the real output contains that
    module's own expected pass message.
    """
    response = flask_client.post(f"/run/program/{module}")
    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert expected_text in data["output"]


def test_run_program_unknown_module_is_rejected(flask_client):
    """
    Priority: P0 - this is what stops an arbitrary string from reaching the
    real subprocess call unchecked.

    Entry: POST /run/program/<module> with a module name that isn't in the
    allowed set.

    Exit: status 400, ok is false, and no build or run is attempted.
    """
    response = flask_client.post("/run/program/not_a_real_module")
    data = response.get_json()

    assert response.status_code == 400
    assert data["ok"] is False


def test_run_program_full_mission_succeeds(flask_client):
    """
    Priority: P0 - proves the dashboard's "Full Mission" button actually
    drives the real end-to-end mission, not a stand-in.

    Entry: POST /run/program/full, against the real, committed mission.cfg.

    Exit: status 200, ok is true, and the output shows the mission actually
    reached payload release.
    """
    response = flask_client.post("/run/program/full")
    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert "Payload released." in data["output"]


def test_db_telemetry_reports_no_rows_when_missing(flask_client):
    """
    Priority: P1 - the database panel must degrade gracefully before any
    mission has ever been run, not error out.

    Entry: telemetry.db deleted before the request.

    Exit: status 200, ok is true, rows is empty, and a helpful message is
    included instead of a raw error.
    """
    TELEMETRY_DB.unlink(missing_ok=True)

    response = flask_client.get("/db/telemetry")
    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert data["rows"] == []
    assert data["message"] is not None


def test_db_telemetry_reflects_a_real_mission_run(flask_client):
    """
    Priority: P0 - proves the database panel reads the real file the
    program really wrote, not a fixture or a stand-in.

    Entry: run the full mission through the dashboard first, then query
    the database route.

    Exit: status 200, at least one row is returned, and the last row shows
    the mission's real final state.
    """
    flask_client.post("/run/program/full")

    response = flask_client.get("/db/telemetry")
    data = response.get_json()

    assert response.status_code == 200
    assert data["ok"] is True
    assert len(data["rows"]) > 0

    last_row = data["rows"][-1]
    assert last_row["state"] == "PayloadReleased"
    assert last_row["deployed"] == "true"
    assert (last_row["x"], last_row["y"]) == (30.0, 40.0)


@pytest.mark.parametrize("module, expected_text", [
    *[(module, text.replace(": PASS", ": FAIL")) for module, text in ALL_MODULES_AND_EXPECTED_PASS_TEXT[:5]],
    ("preparation", "Preparation: FAIL"),
    ("deployment", "Deployment readiness: FAIL"),
    ("flight", "Invalid destination:"),
    ("full", "Aborting launch."),
])
def test_negative_check_returns_real_failure_without_changing_mission(flask_client, module, expected_text):
    """P0: inject one unhealthy input; real check exits 1, preserving config and telemetry."""
    config_before = (PROJECT_ROOT / "mission.cfg").read_bytes()
    database_before = TELEMETRY_DB.read_bytes() if TELEMETRY_DB.exists() else None
    response = flask_client.post(f"/run/negative/{module}")
    data = response.get_json()
    assert response.status_code == 200
    assert data["ok"] is False
    assert data["returncode"] == 1
    assert data["stage"] == "run"
    assert data["expected_failure"] is True
    assert expected_text in data["output"]
    if module == "full":
        assert [row["state"] for row in data["telemetry_rows"]] == ["Idle", "Preparing", "Failed"]
        assert all(row["deployed"] == "false" for row in data["telemetry_rows"])
        assert "Liftoff!" not in data["output"]
        assert "Payload released." not in data["output"]
    elif module == "flight":
        assert "Liftoff!" not in data["output"]
    assert (PROJECT_ROOT / "mission.cfg").read_bytes() == config_before
    assert (TELEMETRY_DB.read_bytes() if TELEMETRY_DB.exists() else None) == database_before
    # A subsequent regular check still succeeds after fault injection.
    assert flask_client.post(f"/run/program/{module}").get_json()["ok"] is True


def test_negative_scenario_rejects_unknown_modules(flask_client, dashboard_app, monkeypatch):
    """P0: reject unknown scenario names before any subprocess runs."""
    import importlib
    module = importlib.import_module(dashboard_app.import_name)

    def unexpected_run(*args, **kwargs):
        pytest.fail("Invalid negative check must not build or execute")

    monkeypatch.setattr(module, "_run", unexpected_run)
    for name in ["payload", "negative", "not_a_check"]:
        assert flask_client.post(f"/run/negative/{name}").status_code == 400


@pytest.mark.parametrize("suite, expected_code, expected_output", [
    ("cpp", 8, "[  FAILED  ] FailureDemo.EmptyFuelPassesIntentionally"),
    ("python", 1, "AssertionError: Intentional failure demo:"),
])
def test_suite_failure_demo_is_isolated(flask_client, suite, expected_code, expected_output):
    """P1: opt-in demos produce real runner failures without changing mission data or normal CTest discovery."""
    import subprocess
    config_before = (PROJECT_ROOT / "mission.cfg").read_bytes()
    database_before = TELEMETRY_DB.read_bytes() if TELEMETRY_DB.exists() else None
    before = subprocess.run(["ctest", "--test-dir", str(PROJECT_ROOT / "build"), "-N"],
                            capture_output=True, text=True, check=True).stdout
    data = flask_client.post(f"/run/{suite}/failure").get_json()
    assert data["ok"] is False
    assert data["stage"] == "test"
    assert data["failure_demo"] is True
    assert data["expected_failure"] is True
    assert data["returncode"] == expected_code
    assert expected_output in data["output"]
    assert (PROJECT_ROOT / "mission.cfg").read_bytes() == config_before
    assert (TELEMETRY_DB.read_bytes() if TELEMETRY_DB.exists() else None) == database_before
    after = subprocess.run(["ctest", "--test-dir", str(PROJECT_ROOT / "build"), "-N"],
                           capture_output=True, text=True, check=True).stdout
    assert before == after
    assert "IntentionalCppFailure" not in after
