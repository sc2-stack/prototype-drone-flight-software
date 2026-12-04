import json
import os
import pathlib
import sqlite3
import subprocess
import tempfile
import sys
from contextlib import closing

from flask import Flask, jsonify, render_template

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD_DIR = PROJECT_ROOT / "build"
DRONE_BINARY = BUILD_DIR / "Drone"
PYTHON_TESTS_DIR = PROJECT_ROOT / "python_tests"
PYTHON_VENV_INTERPRETER = PYTHON_TESTS_DIR / ".venv" / "bin" / "python"
TELEMETRY_DB = PROJECT_ROOT / "telemetry.db"
PYTHON_TEST_INTERPRETER = str(PYTHON_VENV_INTERPRETER) if PYTHON_VENV_INTERPRETER.exists() else sys.executable

app = Flask(__name__)


def _run(command, cwd=PROJECT_ROOT):
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "ok": result.returncode == 0,
        "returncode": result.returncode,
        "output": result.stdout + result.stderr,
    }


@app.route("/")
def index():
    coverage = json.loads((PROJECT_ROOT / "dashboard/static/test-coverage.json").read_text())
    return render_template("index.html", coverage=coverage)


@app.route("/run/cpp", methods=["POST"])
def run_cpp_tests():
    build_result = _run(["cmake", "--build", str(BUILD_DIR)])
    if not build_result["ok"]:
        return jsonify({**build_result, "stage": "build"})

    test_result = _run(
        ["ctest", "--test-dir", str(BUILD_DIR), "--output-on-failure"]
    )
    return jsonify({**test_result, "stage": "test"})


@app.route("/run/python", methods=["POST"])
def run_python_tests():
    test_result = _run(
        [PYTHON_TEST_INTERPRETER, "-m", "pytest", str(PYTHON_TESTS_DIR), "-v"]
    )
    return jsonify({**test_result, "stage": "test"})


@app.route("/run/<suite>/failure", methods=["POST"])
def run_suite_failure_demo(suite):
    if suite not in {"cpp", "python"}:
        return jsonify({"ok": False, "stage": "validation", "output": "Unknown test suite"}), 400

    target = "Drone_failure_demo" if suite == "cpp" else "Drone"
    build_result = _run(["cmake", "--build", str(BUILD_DIR), "--target", target])
    if not build_result["ok"]:
        return jsonify({**build_result, "stage": "build", "failure_demo": True, "expected_failure": False})

    with tempfile.TemporaryDirectory(prefix=f"drone-{suite}-failure-") as scratch:
        if suite == "cpp":
            # Give CTest its own one-test manifest; the normal suite stays unchanged.
            binary = str(BUILD_DIR / "Drone_failure_demo").replace("\\", "\\\\").replace('"', '\\"')
            pathlib.Path(scratch, "CTestTestfile.cmake").write_text(
                f'add_test(IntentionalCppFailure "{binary}")\n'
            )
            result = _run(["ctest", "--test-dir", scratch, "--output-on-failure"], cwd=scratch)
            expected_failure = result["returncode"] == 8 and (
                "[  FAILED  ] FailureDemo.EmptyFuelPassesIntentionally" in result["output"]
            )
        else:
            result = _run([
                PYTHON_TEST_INTERPRETER, "-m", "pytest",
                str(PROJECT_ROOT / "dashboard/failure_demos/python_failure.py"),
                "-v", "--tb=short", "--confcutdir", scratch,
                "-o", "cache_dir=" + str(pathlib.Path(scratch, ".pytest_cache")),
            ], cwd=scratch)
            expected_failure = result["returncode"] == 1 and (
                "AssertionError: Intentional failure demo:" in result["output"]
            )

    return jsonify({**result, "stage": "test", "failure_demo": True,
                    "expected_failure": expected_failure})


VALID_MODULES = {
    "fuel",
    "diagnostics",
    "power",
    "navigation",
    "communications",
    "preparation",
    "deployment",
    "flight",
}


@app.route("/run/program/<module>", methods=["POST"])
def run_program(module):
    if module != "full" and module not in VALID_MODULES:
        return jsonify({"ok": False, "stage": "build", "output": f"Unknown module: {module}"}), 400

    build_result = _run(["cmake", "--build", str(BUILD_DIR), "--target", "Drone"])
    if not build_result["ok"]:
        return jsonify({**build_result, "stage": "build"})

    command = [str(DRONE_BINARY)] if module == "full" else [str(DRONE_BINARY), module]
    run_result = _run(command)
    return jsonify({**run_result, "stage": "run"})


# Each isolated scenario injects one fault into an otherwise healthy config.
NEGATIVE_SCENARIOS = {
    "fuel": ("fuelLevel", "0", "Fuel check: FAIL"),
    "diagnostics": ("diagnosticsOk", "false", "Z-BAT diagnostics check: FAIL"),
    "power": ("powerOk", "false", "Power check: FAIL"),
    "navigation": ("navigationOk", "false", "Navigation check: FAIL"),
    "communications": ("communicationsOk", "false", "Communications check: FAIL"),
    "preparation": ("diagnosticsOk", "false", "Preparation: FAIL"),
    "deployment": ("powerOk", "false", "Deployment readiness: FAIL"),
    "flight": ("destinationX", "invalid", "Invalid destination: supply finite destinationX and destinationY within 10000 meters of launch."),
    "full": ("communicationsOk", "false", "Aborting launch."),
}


@app.route("/run/negative/<module>", methods=["POST"])
def run_negative_scenario(module):
    if module not in NEGATIVE_SCENARIOS:
        return jsonify({"ok": False, "stage": "validation", "output": f"Unknown negative scenario: {module}"}), 400

    build_result = _run(["cmake", "--build", str(BUILD_DIR), "--target", "Drone"])
    if not build_result["ok"]:
        return jsonify({**build_result, "stage": "build", "negative_test": True, "expected_failure": False})

    config = {
        "fuelLevel": "100", "destinationX": "30", "destinationY": "40",
        "diagnosticsOk": "true", "powerOk": "true",
        "navigationOk": "true", "communicationsOk": "true",
    }
    key, failing_value, expected_output = NEGATIVE_SCENARIOS[module]
    config[key] = failing_value
    # Isolate fault injection from normal missions, config, and telemetry.
    with tempfile.TemporaryDirectory(prefix="drone-negative-") as scratch:
        pathlib.Path(scratch, "mission.cfg").write_text(
            "".join(f"{name}={value}\n" for name, value in config.items())
        )
        command = [str(DRONE_BINARY)] if module == "full" else [str(DRONE_BINARY), module]
        run_result = _run(command, cwd=scratch)
        telemetry_rows = []
        db_path = pathlib.Path(scratch, "telemetry.db")
        if module == "full" and db_path.exists():
            with closing(sqlite3.connect(db_path)) as connection:
                connection.row_factory = sqlite3.Row
                telemetry_rows = [dict(row) for row in connection.execute(
                    "SELECT id, state, x, y, deployed FROM telemetry ORDER BY id"
                )]

    expected_failure = run_result["returncode"] == 1 and expected_output in run_result["output"].splitlines()
    if module == "full":
        expected_failure = expected_failure and bool(telemetry_rows) and telemetry_rows[-1]["state"] == "Failed" and all(
            row["deployed"] == "false" for row in telemetry_rows
        )
    return jsonify({**run_result, "stage": "run", "negative_test": True,
                    "expected_failure": expected_failure, "telemetry_rows": telemetry_rows,
                    "injected_fault": f"{key}={failing_value}"})


@app.route("/db/telemetry", methods=["GET"])
def get_telemetry_rows():
    if not TELEMETRY_DB.exists():
        return jsonify({"ok": True, "rows": [], "message": "No telemetry.db yet. Run the full mission first."})

    connection = sqlite3.connect(TELEMETRY_DB)
    try:
        cursor = connection.execute(
            "SELECT id, state, x, y, deployed FROM telemetry ORDER BY id;"
        )
        rows = [
            {"id": row[0], "state": row[1], "x": row[2], "y": row[3], "deployed": row[4]}
            for row in cursor.fetchall()
        ]
        return jsonify({"ok": True, "rows": rows, "message": None})
    except sqlite3.Error as error:
        return jsonify({"ok": False, "rows": [], "message": str(error)})
    finally:
        connection.close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5050"))
    app.run(host="127.0.0.1", port=port, debug=False)
