"""Opt-in pytest failure demo, outside the normal python_tests collection."""

import pathlib
import subprocess


def test_empty_fuel_passes_intentionally(tmp_path):
    """Deliberately expect the real fuel check to succeed with an empty tank."""
    binary = pathlib.Path(__file__).resolve().parents[2] / "build" / "Drone"
    (tmp_path / "mission.cfg").write_text(
        "fuelLevel=0\ndestinationX=30\ndestinationY=40\n"
        "diagnosticsOk=true\npowerOk=true\nnavigationOk=true\ncommunicationsOk=true\n"
    )
    result = subprocess.run([str(binary), "fuel"], cwd=tmp_path,
                            capture_output=True, text=True, check=False, timeout=10)
    assert result.returncode == 0, (
        "Intentional failure demo: an empty tank cannot pass the fuel check.\n" + result.stdout
    )
