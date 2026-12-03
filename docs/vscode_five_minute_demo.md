# Five minute VS Code interview demo

Purpose: demonstrate C++ debugging, Python automation, failure analysis, test isolation, and CI for the Software Automation Test Engineer role. Read only the quoted passages aloud. Actions and commands are presenter instructions. Rehearse once with a timer; the five minutes includes typing, navigation, and test execution.

## Before the interview

- Open this repository in VS Code. Keep an integrated terminal at the project root, not inside `build`.
- Confirm `mission.cfg` has fuel 100, destination 30 and 40, and every readiness flag true.
- Configure and build before the timer starts:

  ```sh
  cmake -S . -B build -DCMAKE_BUILD_TYPE=Debug
  cmake --build build
  ```

- Rehearse the existing **Debug Drone (full mission)** configuration. It needs the VS Code C/C++ extension and a working LLDB installation. Python debugging uses the Python Debugger extension.
- Set a breakpoint in `src/mission/mission.cpp` on `return prepReady ? MissionState::Flying : MissionState::Failed;`. Disable other breakpoints.
- Have these files open: `mission.cfg`, `src/mission/mission.cpp`, `python_tests/test_drone_end_to_end.py`, and `.github/workflows/ci.yml`.
- Run both normal suites once before presenting. Use a disposable demo checkout/database: some existing end-to-end tests reset the project-root `telemetry.db`.

  ```sh
  ctest --test-dir build --output-on-failure
  python_tests/.venv/bin/python -m pytest python_tests -q
  ```

- Copy the live-demo commands below into a scratch editor so you can paste them. Verify `sqlite3` is available. Do not install dependencies during the five minutes.

## 0:00 to 0:35 — Frame the engineering problem

**Show:** VS Code Explorer, briefly pointing to `src`, `tests`, `python_tests`, and `dashboard`.

**Say:**

> “This is my X-BAT-themed software test prototype. It is a simulator, with no Shield AI flight software or aircraft hardware integration. I’m using it to demonstrate how I would test a system with multiple readiness checks and mission phases.
>
> The system under test is C++20. Python drives the compiled executable and dashboard tests, while SQLite records mission evidence. I’ll show a successful mission, inspect a transition in the debugger, then verify an injected failure.”

## 0:35 to 1:20 — Run the real program and inspect evidence

**Show:** `mission.cfg`. Point to destination coordinates and readiness flags. Run in the integrated terminal:

```sh
./build/Drone
echo "Mission exit code: $?"
sqlite3 -header -column telemetry.db 'SELECT state, x, y, deployed FROM telemetry ORDER BY id DESC LIMIT 1;'
```

**Say while running:**

> “The configuration defines a target at thirty, forty meters in local coordinates. This is a fifty-meter route from the origin. The executable performs preparation, moves toward the target, and checks deployment readiness.
>
> I verify more than the success message. The process should exit zero, and the final database row should show PayloadReleased, coordinates thirty and forty, and deployed true. That gives me independently observable acceptance criteria across the process and its persisted output.”

**Expected:** exit code `0`; final row `PayloadReleased | 30.0 | 40.0 | true`.

## 1:20 to 2:10 — Explain testable C++ design and debug it

**Show:** `src/mission/mission.cpp`. Select **Debug Drone (full mission)** in Run and Debug and press F5. At the prepared breakpoint, show Variables and Call Stack. Inspect `current`, `prepReady`, `position`, and `destination`. Continue with F5, then disable the breakpoint.

**Say:**

> “The mission transition function is separate from file access, logging, and movement side effects. That lets me test a transition directly with controlled inputs.
>
> Here we are paused at the preparation decision. I can inspect readiness and position, and the call stack shows how execution reached this point. With readiness true, the next state is Flying; with readiness false, it must be Failed.
>
> When diagnosing a failure, I would compare the actual state and inputs with the expected transition, then trace the readiness result back to the individual check. That narrows the fault before changing code.”

**If the debugger fails:** spend no more than ten seconds on it. Show the same branch in the source and say, “I’ll use the automated transition tests to verify that decision,” then continue. Do not claim a successful debugger demonstration.

## 2:10 to 3:10 — Prove a mission failure is handled correctly

**Show:** `test_aborts_and_logs_failed_when_prep_check_fails` in `python_tests/test_drone_end_to_end.py`. Point to `tmp_path`, `powerOk=false`, `subprocess.run`, and the assertions. Run:

```sh
python_tests/.venv/bin/python -m pytest python_tests/test_drone_end_to_end.py::test_aborts_and_logs_failed_when_prep_check_fails -v
```

**Say:**

> “This Python test injects offline power into a temporary mission configuration and runs the real compiled C++ binary. Its working directory and database are isolated from the normal mission.
>
> It checks exit code one, a terminal Failed state, deployed false, and coordinates still at the origin. Those assertions prove the mission aborted before movement or payload release.
>
> The mission fails, and the test passes because that rejection is the required behavior. If it unexpectedly succeeded, the assertion would fail. If this regressed, I would first reproduce this single test, inspect the assertion and captured process output, then follow the readiness decision in C++.”

**Expected:** this negative-behavior test reports `PASSED`. The invoked mission's exit code is `1`; pytest itself exits `0`.

## 3:10 to 4:15 — Show test layers and regression protection

**Show:** `tests/tests.cpp`. Point to a `HasFuel` test, a `PrepareForFlightIntegration` test, and a `DroneEndToEnd` test. Run:

```sh
ctest --test-dir build --output-on-failure
```

**Say:**

> “The C++ suite has different layers: small unit tests for fuel and coordinate movement, integration tests that combine readiness checks, and end-to-end tests involving the executable and database.
>
> The coordinate tests include negative coordinates, invalid inputs, and clamping the last movement step so the vehicle reaches the target without overshooting. The state tests check both successful transitions and failure paths.
>
> Python adds process, API, and browser coverage. I use focused tests while investigating a defect, then the broader suite to look for regressions. For a fix, I would add a test that reproduces the original failure and verify that it fails before the fix and passes afterward.”

**Expected:** the current C++ inventory is 42 passing tests. The current normal Python inventory is 62; cite that result only if you verified it before the demo. If execution runs long, explain the test layers while it runs and move on at 4:15.

## 4:15 to 5:00 — Connect it to CI and engineering judgment

**Show:** `.github/workflows/ci.yml`, then briefly VS Code Source Control. Do not stage, commit, or push during the demo.

**Say:**

> “The repository uses GitHub Actions on Ubuntu for pushes and pull requests. C++ and Python jobs build the artifact and run their tests; the C++ job also runs static analysis. The same configure, build, and test stages translate to GitLab CI.
>
> In review, I would look for clear failure output, isolated fixtures, and tests that protect the changed behavior. One improvement I would prioritize here is moving every end-to-end test to a temporary directory; some success tests still reset the shared database.
>
> The Python dependencies are pinned, but I would not call the entire build reproducible yet. Containerized runners and stronger dependency controls would be useful next steps. This project demonstrates the workflow I’d bring to the role: reproduce, isolate, diagnose, and automate the verification.”

Stop at five minutes. Invite questions rather than starting a second feature tour.

## Follow-up answers to keep accurate

- **Is this autonomous flight software?** “It is a deterministic software simulator. It does not model aircraft dynamics, hardware timing, sensor fusion, or Hivemind.”
- **Does the negative test prove everything is safe?** “It verifies a specific software contract under an injected fault. Aircraft-level safety claims require much broader analysis and verification.”
- **Have you implemented GitLab, Nix, Docker, Kubernetes, or ROS here?** “This repository demonstrates GitHub Actions. Those other tools are not implemented here.” Discuss any separate experience only if it is yours.
- **What about MISRA?** “There is a cppcheck MISRA check in CI with partial coverage. That does not establish MISRA compliance or aviation certification.”
- **How would you improve failure diagnosis?** “Publish test reports and captured logs as CI artifacts, identify the failing build/run/test stage, preserve the configuration, and reproduce the smallest failing case.” These are proposed improvements, not claims about the current workflow.
- **How would you show a real failed assertion?** The dashboard has isolated C++ and Python **Fail demo** controls. They deliberately assert an incorrect outcome and are separate from normal suite discovery. Reserve them for questions so the main demo stays within five minutes.
