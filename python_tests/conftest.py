import os
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

import pytest

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
DRONE_BINARY = PROJECT_ROOT / "build" / "Drone"
DASHBOARD_DIR = PROJECT_ROOT / "dashboard"
DASHBOARD_TEST_PORT = 5099


@pytest.fixture(scope="session")
def drone_binary():
    """Path to the real, compiled Drone binary. Fails loudly if it hasn't
    been built yet, rather than letting every test fail with a confusing
    'file not found' error."""
    if not DRONE_BINARY.exists():
        pytest.fail(
            f"Drone binary not found at {DRONE_BINARY}. "
            "Build it first with: cmake --build build"
        )
    return DRONE_BINARY


@pytest.fixture(scope="session")
def dashboard_app():
    """The dashboard's real Flask app object, imported directly - not run
    as a server. Lets route tests call it in-process through Flask's own
    test client, with no network involved."""
    sys.path.insert(0, str(DASHBOARD_DIR))
    import app as dashboard_module

    return dashboard_module.app


@pytest.fixture
def flask_client(dashboard_app):
    """A Flask test client for the dashboard app - hits routes in-process,
    no real HTTP, no real server needed."""
    return dashboard_app.test_client()


@pytest.fixture(scope="session")
def dashboard_server():
    """Starts the real dashboard as a live subprocess on a dedicated test
    port, for tests that need an actual browser to load it over HTTP.
    Waits until it responds before handing back the base URL, and always
    stops it afterward."""
    process = subprocess.Popen(
        [sys.executable, str(DASHBOARD_DIR / "app.py")],
        cwd=PROJECT_ROOT,
        env={**os.environ, "PORT": str(DASHBOARD_TEST_PORT)},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    base_url = f"http://127.0.0.1:{DASHBOARD_TEST_PORT}"

    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(base_url, timeout=0.5)
                break
            except (urllib.error.URLError, ConnectionError):
                time.sleep(0.1)
        else:
            process.terminate()
            pytest.fail(f"Dashboard server never came up at {base_url}")

        yield base_url
    finally:
        process.terminate()
        process.wait(timeout=5)
