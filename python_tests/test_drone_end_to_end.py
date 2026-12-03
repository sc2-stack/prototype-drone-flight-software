"""End-to-end tests for the real, compiled Drone binary.

These are the Python-side mirror of the DroneEndToEnd tests already in
tests/tests.cpp - same checks, driven from the test automation language the
job actually wants (Python), against the real artifact, not a test double.
"""

import sqlite3

import pytest
import subprocess


def _last_telemetry_row(db_path):
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.execute(
            "SELECT state, deployed, x, y FROM telemetry ORDER BY id DESC LIMIT 1;"
        )
        return cursor.fetchone()
    finally:
        connection.close()


def test_produces_successful_telemetry_run(drone_binary, monkeypatch):
    """
    Priority: P0 - the single strongest build-acceptance check available;
    exercises the real binary, real config file, and real database together.

    Entry: the real, committed mission.cfg (every check true), a fresh
    telemetry.db.

    Exit: the Drone process exits 0, and telemetry.db's last row is
    state="PayloadReleased", deployed="true".
    """
    project_root = drone_binary.parent.parent
    monkeypatch.chdir(project_root)

    db_path = project_root / "telemetry.db"
    db_path.unlink(missing_ok=True)

    result = subprocess.run(
        [str(drone_binary)], capture_output=True, text=True, check=False
    )

    assert result.returncode == 0

    state, deployed, x, y = _last_telemetry_row(db_path)
    assert state == "PayloadReleased"
    assert deployed == "true"
    assert (x, y) == (30.0, 40.0)


def test_aborts_and_logs_failed_when_prep_check_fails(drone_binary, tmp_path):
    """
    Priority: P0 - the mirror image of the test above; proves the real
    system correctly aborts instead of just correctly succeeding.

    Entry: an isolated scratch mission.cfg with powerOk=false, a fresh
    scratch telemetry.db (the real project-root files are never touched).

    Exit: the Drone process exits 1, and telemetry.db's last row is
    state="Failed", deployed="false".
    """
    config_path = tmp_path / "mission.cfg"
    config_path.write_text(
        "fuelLevel=100.0\n"
        "destinationX=30.0\n"
        "destinationY=40.0\n"
        "diagnosticsOk=true\n"
        "powerOk=false\n"
        "navigationOk=true\n"
        "communicationsOk=true\n"
    )

    db_path = tmp_path / "telemetry.db"

    result = subprocess.run(
        [str(drone_binary)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1

    state, deployed, x, y = _last_telemetry_row(db_path)
    assert state == "Failed"
    assert deployed == "false"
    assert (x, y) == (0.0, 0.0)


@pytest.mark.parametrize("destination", [(0, 0), (-3, 4), (3, -4), (-3, -4), (0.2, 0.3), (0, 5), (5, 0)])
def test_reaches_coordinate_destination(drone_binary, tmp_path, destination):
    """P0: from a fresh config, arrive exactly at destinations in any direction."""
    x, y = destination
    (tmp_path / "mission.cfg").write_text(
        f"fuelLevel=100\ndestinationX={x}\ndestinationY={y}\n"
        "diagnosticsOk=true\npowerOk=true\nnavigationOk=true\ncommunicationsOk=true\n"
    )
    result = subprocess.run([str(drone_binary)], cwd=tmp_path, capture_output=True,
                            text=True, timeout=10, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _last_telemetry_row(tmp_path / "telemetry.db") == ("PayloadReleased", "true", x, y)


@pytest.mark.parametrize("coordinates", ["", "destinationX=3\n", "destinationY=4\n",
    "destinationX=nan\ndestinationY=4\n", "destinationX=3\ndestinationY=inf\n",
    "destinationX=3junk\ndestinationY=4\n", "destinationX=10001\ndestinationY=0\n",
    "destinationX=3\ndestinationY=4\ndestinationX=invalid\n"])
def test_invalid_destination_blocks_flight(drone_binary, tmp_path, coordinates):
    """P0: missing, malformed, nonfinite, or excessive coordinates cannot launch."""
    (tmp_path / "mission.cfg").write_text(
        "fuelLevel=100\ndiagnosticsOk=true\npowerOk=true\n"
        "navigationOk=true\ncommunicationsOk=true\n" + coordinates
    )
    result = subprocess.run([str(drone_binary)], cwd=tmp_path, capture_output=True,
                            text=True, timeout=10, check=False)
    assert result.returncode == 1
    assert "Invalid destination" in result.stdout
    assert "Liftoff!" not in result.stdout


def test_preserves_legacy_altitude_telemetry(drone_binary, tmp_path):
    """P0: migration archives old rows and new coordinate runs append successfully."""
    db = tmp_path / "telemetry.db"
    with sqlite3.connect(db) as connection:
        connection.executescript(
            "CREATE TABLE telemetry (id INTEGER PRIMARY KEY AUTOINCREMENT, state TEXT NOT NULL, "
            "altitude REAL NOT NULL, deployed TEXT NOT NULL);"
            "INSERT INTO telemetry (state, altitude, deployed) VALUES ('Flying', 42, 'false');"
        )
    (tmp_path / "mission.cfg").write_text(
        "fuelLevel=100\ndestinationX=3\ndestinationY=4\n"
        "diagnosticsOk=true\npowerOk=true\nnavigationOk=true\ncommunicationsOk=true\n"
    )
    for _ in range(2):
        result = subprocess.run([str(drone_binary)], cwd=tmp_path, capture_output=True,
                                text=True, timeout=10, check=False)
        assert result.returncode == 0
        assert "Failed to" not in result.stdout
    with sqlite3.connect(db) as connection:
        assert connection.execute("SELECT state, altitude FROM telemetry_altitude_legacy").fetchall() == [("Flying", 42)]
        assert connection.execute("SELECT count(*) FROM telemetry WHERE state='PayloadReleased'").fetchone() == (2,)
    assert _last_telemetry_row(db) == ("PayloadReleased", "true", 3, 4)
