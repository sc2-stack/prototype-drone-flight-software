# Drone Flight Software — Test Plan

Dec 3, 2026 · @Ryan Aquino

## 1. Purpose and Scope

This document specifies how Drone's flight software is verified: test strategy, priority classification, coverage, and the CI/CD gate that enforces it. It maps each automated test case back to the user stories defined in the companion Program Design Document, so every test traces to a concrete requirement rather than existing for its own sake. The companion document covers the system itself; this one covers only how it is tested.

## 2. System Overview

Drone is a simulated autonomous drone flight software system (C++20) built specifically to practice the responsibilities in Shield AI's Software Test Automation Engineer posting: building test automation tooling for autonomy/embedded/GNC software, triaging CI failures into clear categories, maintaining integration/SIL test suites, and running tests automatically in CI/CD.

The system simulates five pre-flight checks (fuel, diagnostics, power, navigation, communications) gating launch, a deployment-readiness recheck (power, navigation, communications) gating payload release, and a pure state-machine transition function (`step()`) that makes every mission decision. 104 automated cases cover it — 42 in C++ (GoogleTest/CTest) and 62 in Python (pytest) — plus a Flask dashboard that runs any individual check, any mission phase, or the full mission, and displays the real SQLite telemetry log it produces.

The diagnostics check represents simulated X-BAT avionics, flight-control, and propulsion/thrust-vectoring readiness. It remains one aggregate `diagnosticsOk` input; the suite verifies module dispatch and that a false result blocks launch, not actual aircraft hardware behavior.

## 3. Test Strategy

Four test categories, each answering a different question:

- **Unit** — does one function work in isolation? Mocks (GoogleMock) stand in for every real dependency, so nothing outside the function under test can affect the result.
- **Integration** — do multiple real pieces work correctly together, with no mocks? This is what actually proves a combined check (like `prepareForFlight()`'s five-check `&&` chain) blocks launch on a real failure, not just that one piece can report failure in isolation.
- **Regression** — does a known-good result stay known-good? These lock in exact values (a committed config file's parsed output) or a specific bug fix (a malformed config value no longer crashing the program), so a future change can't silently undo either.
- **End-to-end** — does the whole compiled program actually work, run as a real subprocess, checked against its real output and real database? No piece is isolated or faked here.

The same four categories exist in both the C++ suite (GoogleTest/CTest) and the Python suite (pytest). The Python layer additionally covers the dashboard itself (Flask routes plus real-browser tests via Playwright), since the dashboard is new surface area the C++ suite has no way to exercise.

## 4. Test Cases by User Story

Each user story in the Program Design Document is verified by the automated test case(s) below. A story's acceptance criteria are listed separately where different tests cover different criteria.

| Story ID | Title | Persona | Summary |
| --- | --- | --- | --- |
| US-FSM-001 | Pre-Flight Readiness Gate | Test Engineer | All five pre-flight checks must pass before launch; any single failure blocks it. |
| US-FSM-002 | Deployment Readiness Recheck | Mission Operator | Power, navigation, and communications are rechecked immediately before payload release. |
| US-TEL-001 | Persistent Telemetry Logging | Test Engineer | Every state transition and position is written to a real SQLite database as it happens. |
| US-DSH-001 | Isolated Module Execution via Dashboard | Test Engineer | Any check, phase, or the full mission can be run from the dashboard and shows real output. |
| US-CI-001 | Automated Build and Test on Every Push | CI/CD Pipeline | The C++ and Python suites build and run automatically on every push and pull request. |
| US-CFG-001 | Fail-Safe Configuration Loading | Flight Software Developer | Missing or malformed config falls back to safe defaults instead of crashing or truncating. |

| User Story | AC | Behavior (Given / When / Then) | Test Case(s) |
| --- | --- | --- | --- |
| US-FSM-001 — Pre-Flight Readiness Gate | AC1 | **Given** all five pre-flight checks are true, **when** `step()` is called from `Preparing` with `prepReady=true`, **then** the next state is `Flying`. | `Step.PreparingMovesToFlyingWhenReady` |
| US-FSM-001 | AC2 | **Given** any one of the five checks evaluates false, **when** `step()` is called from `Preparing`, **then** the next state is `Failed`, not `Flying`. | `Step.PreparingMovesToFailedWhenNotReady` |
| US-FSM-001 | AC3 | **Given** each real check needs isolated verification, **when** fuel, diagnostics, power, navigation, and communications are each exercised individually, **then** exactly that check's failure — and no other — determines the false result. | `PrepareForFlightIntegration.*` (6 tests, one per real check) |
| US-FSM-002 — Deployment Readiness Recheck | AC1 | **Given** the aircraft has reached `DestinationReached` and power/navigation/communications report healthy, **when** `step()` is called with `deploymentReady=true`, **then** the next state is `PayloadReleased`. | `Step.DestinationReachedMovesToPayloadReleasedWhenDeploymentIsReady` |
| US-FSM-002 | AC2 | **Given** `DestinationReached` but at least one of power/navigation/communications is unhealthy, **when** `step()` is called with `deploymentReady=false`, **then** the next state is `Failed`, not `PayloadReleased`. | `Step.DestinationReachedMovesToFailedWhenDeploymentIsNotReady` |
| US-FSM-002 | AC3 | **Given** the five pre-flight checks already passed at launch, **when** the deployment recheck runs, **then** only power, navigation, and communications are re-evaluated — fuel and diagnostics are not part of `readyToDeploy()`. | `ReadyToDeployIntegration.*` (4 tests) |
| US-TEL-001 — Persistent Telemetry Logging | AC1 | **Given** a mission is running, **when** the main loop ticks through each state, **then** `TelemetryLog::logState` writes one row with state, x, y, and deployed status for that tick. | `TelemetryLogIntegration.WritesStateToRealDatabase` |
| US-TEL-001 | AC2 | **Given** a tick's state is `PayloadReleased`, **when** that row is written, **then** its `deployed` column is `"true"`; for every other state it is `"false"`. | `test_db_telemetry_reflects_a_real_mission_run` |
| US-TEL-001 | AC3 | **Given** the database file cannot be opened, **when** `TelemetryLog` attempts to open it, **then** the program reports the SQLite error via `sqlite3_errmsg` and continues without crashing. | `TelemetryLogIntegration.HandlesUnopenableDatabaseWithoutCrashing` |
| US-DSH-001 — Isolated Module Execution via Dashboard | AC1 | **Given** the dashboard's `/run/program/<module>` route receives one of the 8 valid module names, **when** the request is POSTed, **then** the real `Drone` binary is rebuilt and run with that argument, and its real stdout is returned. | `test_run_program_each_module_succeeds` (parametrized across all 8 modules) |
| US-DSH-001 | AC2 | **Given** the route receives a module name outside the valid set, **when** the request is POSTed, **then** the server returns HTTP 400 and does not attempt to build or run the binary. | `test_run_program_unknown_module_is_rejected` |
| US-DSH-001 | AC3 | **Given** the "Full Mission" button is clicked in a real browser, **when** the run completes successfully, **then** the Database panel automatically re-queries `telemetry.db` and shows the new row count, with no manual refresh. | `test_clicking_full_mission_populates_database_table` (Playwright) |
| US-CI-001 — Automated Build and Test on Every Push | AC1 | **Given** a push or pull request event, **when** the `ci.yml` workflow runs, **then** the `cpp` and `python` jobs execute in parallel, each building the project independently. | Verified by `.github/workflows/ci.yml` itself, not a unit test — see the CI/CD Pipeline section |
| US-CI-001 | AC2 | **Given** the `cpp` job, **when** it runs, **then** it must pass `ctest`, `static_analysis.sh`, and `misra_check.sh` in sequence, failing the job if any one step fails. | Verified by `.github/workflows/ci.yml` itself |
| US-CI-001 | AC3 | **Given** the `python` job runs on a fresh runner with no local build artifacts, **when** it executes, **then** it builds the `Drone` target itself before running `pytest`. | Verified by `.github/workflows/ci.yml` itself |
| US-CI-001 | AC4 | **Given** the runner has no project-local virtual environment, **when** the Python suite starts the dashboard as a subprocess, **then** it launches it with `sys.executable` rather than a hardcoded venv path. | Verified by `.github/workflows/ci.yml` itself and its real first-run failure |
| US-CFG-001 — Fail-Safe Configuration Loading | AC1 | **Given** `mission.cfg` does not exist, **when** `loadConfig` is called, **then** fuel/status fields default to `0.0` or `false`, and destination coordinates are invalid (NaN). | `LoadConfig.ReturnsSafeDefaultsWhenFileIsMissing` |
| US-CFG-001 | AC2 | **Given** a line has a non-numeric value, **when** that line is parsed, **then** `strtod` fails safely and the field is left at its default rather than crashing the program. | `LoadConfigRegression.FallsBackToDefaultOnMalformedNumber` |
| US-CFG-001 | AC3 | **Given** a config line exceeds `kMaxLineLength`, **when** `getline` sets `failbit` on that line, **then** the parser reports it, clears the stream, and continues parsing subsequent lines rather than silently stopping. | `LoadConfigRegression.ContinuesParsingAfterOverlongLine` |

## 5. Priority Classification

- **P0** — safety-critical, or proves the core mission logic works at all. A failure here means something is fundamentally broken or unsafe: the launch go/no-go gate, the deployment go/no-go gate, the one real fake (`hasFuel`) ever reporting fuel present when there is none, or either direction of the full end-to-end run.
- **P1** — important functionality; a failure is a bug, not a safety hazard: individual check correctness, terminal-state behavior, telemetry integrity, config-drift guards.
- **P2** — low stakes, correctness of a helper with no safety implication: basic arithmetic, an unrealistic edge case.

Priority annotations live next to each test. Coordinate movement and validation add P0/P1 coverage; consult test collection for the current inventory.

## 6. Build Acceptance Gate

The fast pass/fail gate for any change is the P0 tests — they cover the launch gate, the deployment gate, the one real fake, the fail-safe config paths, and both directions of the full end-to-end run. If any P0 test fails, nothing else needs to run yet.

In practice, the CI pipeline below runs the complete suite on every push rather than a filtered P0-only job: the full run is about 1 second for C++ and about 3 seconds for Python, small enough that filtering buys nothing yet. The P0/P1/P2 split exists for triage — when something fails, its priority says how urgently it needs attention — not to skip tests in CI today.

## 7. Coverage Matrix

| Category | C++ | Python | Total |
| --- | --- | --- | --- |
| Unit | 25 | 0 | 25 |
| Integration | 12 | 25 | 37 |
| Regression | 3 | 0 | 3 |
| End-to-end | 2 | 37 | 39 |
| **Total** | **42** | **62** | **104** |

Power, navigation, and communications have mock-based unit tests; fuel has pure-function unit tests. Each of the five pre-flight checks has an integration test proving it actually blocks the combined `prepareForFlight()` result when it fails for real. The deployment recheck (power, navigation, communications again) has the same pairing again against `readyToDeploy()`. The dashboard's 8-module command dispatch is proven individually, not just by code symmetry — a parametrized Python test runs all 8 and checks each one's real pass output.

## 8. Test Case Inventory

Every automated test case across both suites. Parameterized cases have individual IDs; browser tests use Chromium.

A static, searchable HTML edition is served at `/static/test-cases.html` and linked from the dashboard. The full document is also available at `/static/test-case-document.html`, alongside the PDD at `/static/pdd.html`; regenerate these full document pages with `python3 scripts/build_document_pages.py`. Rebuild it after updating this inventory with `python3 scripts/build_test_cases_page.py`. The page is documentation, not a test execution report.

### Dashboard traceability

Every run control and major dashboard section links to its related case IDs. The catalog accepts a `control` URL parameter (for example, `/static/test-cases.html?control=negative-fuel`), supports combining control/suite/type/priority/search filters, and links each case back to the matching dashboard anchors. These links document direct and related coverage; they do not execute tests or report current pass/fail status. Shared mappings are maintained in `dashboard/static/test-coverage.json`; after editing mappings or inventory, run `python3 scripts/build_test_cases_page.py`.

| Test ID | Test Case | Suite | Type | Priority | User Story |
| --- | --- | --- | --- | --- | --- |
| TC-001 | `MoveToward.MovesAlongDiagonal` | C++ | Unit | P1 | — |
| TC-002 | `MoveToward.HandlesNegativeCoordinates` | C++ | Unit | P1 | — |
| TC-003 | `MoveToward.ClampsFinalStep` | C++ | Unit | P0 | — |
| TC-004 | `MoveToward.StaysAtDestination` | C++ | Unit | P1 | — |
| TC-005 | `MoveToward.RejectsInvalidInputs` | C++ | Unit | P0 | — |
| TC-006 | `Position.ArrivalRequiresBothCoordinates` | C++ | Unit | P0 | — |
| TC-007 | `Step.IdleAlwaysMovesToPreparing` | C++ | Unit | P1 | — |
| TC-008 | `Step.PreparingMovesToFlyingWhenReady` | C++ | Unit | P0 | US-FSM-001 |
| TC-009 | `Step.PreparingMovesToFailedWhenNotReady` | C++ | Unit | P0 | US-FSM-001 |
| TC-010 | `Step.FlyingStaysFlyingUntilCoordinatesMatch` | C++ | Unit | P1 | — |
| TC-011 | `Step.FlyingReachesDestinationAtTargetCoordinates` | C++ | Unit | P0 | — |
| TC-012 | `Step.DestinationReachedMovesToPayloadReleasedWhenDeploymentIsReady` | C++ | Unit | P0 | US-FSM-002 |
| TC-013 | `Step.DestinationReachedMovesToFailedWhenDeploymentIsNotReady` | C++ | Unit | P0 | US-FSM-002 |
| TC-014 | `Step.PayloadReleasedIsTerminal` | C++ | Unit | P1 | — |
| TC-015 | `Step.FailedIsTerminal` | C++ | Unit | P1 | — |
| TC-016 | `HasFuel.TrueWhenTankHasFuel` | C++ | Unit | P1 | — |
| TC-017 | `HasFuel.FalseWhenTankIsEmpty` | C++ | Unit | P0 | — |
| TC-018 | `HasFuel.FalseWhenTankIsNegative` | C++ | Unit | P2 | — |
| TC-019 | `CheckCommunicationsLink.ReturnsTrueWhenLinkIsUp` | C++ | Unit | P1 | — |
| TC-020 | `CheckCommunicationsLink.ReturnsFalseWhenLinkIsDown` | C++ | Unit | P1 | — |
| TC-021 | `CheckPower.ReturnsTrueWhenPowerIsOnline` | C++ | Unit | P1 | — |
| TC-022 | `CheckPower.ReturnsFalseWhenPowerIsOffline` | C++ | Unit | P1 | — |
| TC-023 | `CheckNavigation.ReturnsTrueWhenLockIsAcquired` | C++ | Unit | P1 | — |
| TC-024 | `CheckNavigation.ReturnsFalseWhenLockIsLost` | C++ | Unit | P1 | — |
| TC-025 | `LoadConfig.ReturnsSafeDefaultsWhenFileIsMissing` | C++ | Unit | P0 | US-CFG-001 |
| TC-026 | `PrepareForFlightIntegration.ReturnsTrueWhenEveryRealCheckPasses` | C++ | Integration | P0 | US-FSM-001 |
| TC-027 | `PrepareForFlightIntegration.ReturnsFalseWhenFuelIsEmpty` | C++ | Integration | P0 | US-FSM-001 |
| TC-028 | `PrepareForFlightIntegration.ReturnsFalseWhenDiagnosticsFail` | C++ | Integration | P0 | US-FSM-001 |
| TC-029 | `PrepareForFlightIntegration.ReturnsFalseWhenPowerIsOffline` | C++ | Integration | P0 | US-FSM-001 |
| TC-030 | `PrepareForFlightIntegration.ReturnsFalseWhenNavigationIsNotLocked` | C++ | Integration | P0 | US-FSM-001 |
| TC-031 | `PrepareForFlightIntegration.ReturnsFalseWhenCommunicationsAreDown` | C++ | Integration | P0 | US-FSM-001 |
| TC-032 | `ReadyToDeployIntegration.ReturnsTrueWhenEveryRealCheckPasses` | C++ | Integration | P0 | US-FSM-002 |
| TC-033 | `ReadyToDeployIntegration.ReturnsFalseWhenPowerIsOffline` | C++ | Integration | P0 | US-FSM-002 |
| TC-034 | `ReadyToDeployIntegration.ReturnsFalseWhenNavigationIsNotLocked` | C++ | Integration | P0 | US-FSM-002 |
| TC-035 | `ReadyToDeployIntegration.ReturnsFalseWhenCommunicationsAreDown` | C++ | Integration | P0 | US-FSM-002 |
| TC-036 | `TelemetryLogIntegration.WritesStateToRealDatabase` | C++ | Integration | P1 | US-TEL-001 |
| TC-037 | `TelemetryLogIntegration.HandlesUnopenableDatabaseWithoutCrashing` | C++ | Integration | P1 | US-TEL-001 |
| TC-038 | `LoadConfigRegression.MatchesCommittedMissionConfig` | C++ | Regression | P1 | — |
| TC-039 | `LoadConfigRegression.FallsBackToDefaultOnMalformedNumber` | C++ | Regression | P0 | US-CFG-001 |
| TC-040 | `LoadConfigRegression.ContinuesParsingAfterOverlongLine` | C++ | Regression | P0 | US-CFG-001 |
| TC-041 | `DroneEndToEnd.ProducesSuccessfulTelemetryRun` | C++ | End-to-end | P0 | — |
| TC-042 | `DroneEndToEnd.AbortsAndLogsFailedWhenPrepCheckFails` | C++ | End-to-end | P0 | — |
| TC-043 | `test_index_returns_dashboard_page` | Python | Integration | P1 | — |
| TC-044 | `test_run_program_each_module_succeeds[fuel]` | Python | Integration | P0 | US-DSH-001 |
| TC-045 | `test_run_program_each_module_succeeds[diagnostics]` | Python | Integration | P0 | US-DSH-001 |
| TC-046 | `test_run_program_each_module_succeeds[power]` | Python | Integration | P0 | US-DSH-001 |
| TC-047 | `test_run_program_each_module_succeeds[navigation]` | Python | Integration | P0 | US-DSH-001 |
| TC-048 | `test_run_program_each_module_succeeds[communications]` | Python | Integration | P0 | US-DSH-001 |
| TC-049 | `test_run_program_each_module_succeeds[preparation]` | Python | Integration | P0 | US-DSH-001 |
| TC-050 | `test_run_program_each_module_succeeds[deployment]` | Python | Integration | P0 | US-DSH-001 |
| TC-051 | `test_run_program_each_module_succeeds[flight]` | Python | Integration | P0 | US-DSH-001 |
| TC-052 | `test_run_program_unknown_module_is_rejected` | Python | Integration | P0 | US-DSH-001 |
| TC-053 | `test_run_program_full_mission_succeeds` | Python | Integration | P0 | US-DSH-001 |
| TC-054 | `test_db_telemetry_reports_no_rows_when_missing` | Python | Integration | P1 | — |
| TC-055 | `test_db_telemetry_reflects_a_real_mission_run` | Python | Integration | P0 | US-TEL-001 |
| TC-056 | `test_produces_successful_telemetry_run` | Python | End-to-end | P0 | — |
| TC-057 | `test_aborts_and_logs_failed_when_prep_check_fails` | Python | End-to-end | P0 | — |
| TC-058 | `test_page_loads_with_all_three_sections` | Python | End-to-end | P1 | — |
| TC-059 | `test_clicking_fuel_check_shows_ran_ok` | Python | End-to-end | P0 | — |
| TC-060 | `test_clicking_full_mission_populates_database_table` | Python | End-to-end | P0 | US-DSH-001 |
| TC-061 | `test_reaches_coordinate_destination[destination0]` | Python | End-to-end | P0 | — |
| TC-062 | `test_reaches_coordinate_destination[destination1]` | Python | End-to-end | P0 | — |
| TC-063 | `test_reaches_coordinate_destination[destination2]` | Python | End-to-end | P0 | — |
| TC-064 | `test_reaches_coordinate_destination[destination3]` | Python | End-to-end | P0 | — |
| TC-065 | `test_reaches_coordinate_destination[destination4]` | Python | End-to-end | P0 | — |
| TC-066 | `test_reaches_coordinate_destination[destination5]` | Python | End-to-end | P0 | — |
| TC-067 | `test_reaches_coordinate_destination[destination6]` | Python | End-to-end | P0 | — |
| TC-068 | `test_invalid_destination_blocks_flight[]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-069 | `test_invalid_destination_blocks_flight[destinationX=3\n]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-070 | `test_invalid_destination_blocks_flight[destinationY=4\n]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-071 | `test_invalid_destination_blocks_flight[destinationX=nan\ndestinationY=4\n]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-072 | `test_invalid_destination_blocks_flight[destinationX=3\ndestinationY=inf\n]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-073 | `test_invalid_destination_blocks_flight[destinationX=3junk\ndestinationY=4\n]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-074 | `test_invalid_destination_blocks_flight[destinationX=10001\ndestinationY=0\n]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-075 | `test_invalid_destination_blocks_flight[destinationX=3\ndestinationY=4\ndestinationX=invalid\n]` | Python | End-to-end | P0 | US-CFG-001 |
| TC-076 | `test_preserves_legacy_altitude_telemetry` | Python | End-to-end | P0 | US-TEL-001 |
| TC-077 | `test_flight_path_shows_only_latest_mission` | Python | End-to-end | P1 | US-TEL-001 |
| TC-078 | `test_flight_path_clears_when_database_becomes_empty` | Python | End-to-end | P1 | US-TEL-001 |
| TC-079 | `test_flight_path_does_not_claim_arrival_after_failure` | Python | End-to-end | P0 | US-TEL-001 |
| TC-080 | `test_negative_check_returns_real_failure_without_changing_mission[fuel]` | Python | Integration | P0 | US-DSH-001 |
| TC-081 | `test_negative_check_returns_real_failure_without_changing_mission[diagnostics]` | Python | Integration | P0 | US-DSH-001 |
| TC-082 | `test_negative_check_returns_real_failure_without_changing_mission[power]` | Python | Integration | P0 | US-DSH-001 |
| TC-083 | `test_negative_check_returns_real_failure_without_changing_mission[navigation]` | Python | Integration | P0 | US-DSH-001 |
| TC-084 | `test_negative_check_returns_real_failure_without_changing_mission[communications]` | Python | Integration | P0 | US-DSH-001 |
| TC-085 | `test_negative_check_returns_real_failure_without_changing_mission[preparation]` | Python | Integration | P0 | US-DSH-001 |
| TC-086 | `test_negative_check_returns_real_failure_without_changing_mission[deployment]` | Python | Integration | P0 | US-DSH-001 |
| TC-087 | `test_negative_check_returns_real_failure_without_changing_mission[flight]` | Python | Integration | P0 | US-DSH-001 |
| TC-088 | `test_negative_check_returns_real_failure_without_changing_mission[full]` | Python | Integration | P0 | US-DSH-001 |
| TC-089 | `test_negative_scenario_rejects_unknown_modules` | Python | Integration | P0 | US-DSH-001 |
| TC-090 | `test_negative_buttons_show_expected_real_failure[fuel]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-091 | `test_negative_buttons_show_expected_real_failure[diagnostics]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-092 | `test_negative_buttons_show_expected_real_failure[power]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-093 | `test_negative_buttons_show_expected_real_failure[navigation]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-094 | `test_negative_buttons_show_expected_real_failure[communications]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-095 | `test_negative_buttons_show_expected_real_failure[preparation]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-096 | `test_negative_buttons_show_expected_real_failure[deployment]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-097 | `test_negative_buttons_show_expected_real_failure[flight]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-098 | `test_negative_buttons_show_expected_real_failure[full]` | Python | End-to-end | P0 | US-DSH-001 |
| TC-099 | `test_negative_test_highlights_unexpected_pass` | Python | End-to-end | P0 | US-DSH-001 |
| TC-100 | `test_negative_full_mission_plot_refresh_restores_saved_success` | Python | End-to-end | P0 | US-TEL-001 |
| TC-101 | `test_suite_failure_demo_is_isolated[cpp]` | Python | Integration | P1 | US-DSH-001 |
| TC-102 | `test_suite_failure_demo_is_isolated[python]` | Python | Integration | P1 | US-DSH-001 |
| TC-103 | `test_suite_failure_demo_button_shows_expected_failure[cpp]` | Python | End-to-end | P1 | US-DSH-001 |
| TC-104 | `test_suite_failure_demo_button_shows_expected_failure[python]` | Python | End-to-end | P1 | US-DSH-001 |

Additional coordinate regression coverage in `test_drone_end_to_end.py`:

- `test_reaches_coordinate_destination` (7 cases): origin, negative quadrants, fractional destinations, and axis-aligned travel; asserts final telemetry coordinates.
- `test_invalid_destination_blocks_flight` (8 cases): missing fields, NaN, infinity, partial numbers, excessive range, and a malformed duplicate; asserts failure before liftoff.
- `test_preserves_legacy_altitude_telemetry` (1 case): archives legacy altitude rows and runs two coordinate missions to verify migration is repeatable without data loss.

The flight-path browser tests also cover separation of consecutive missions, negative coordinates, clearing stale plots after an empty refresh, and failed missions that have not reached the destination.

Negative-test coverage: nine parametrized route cases verify real exit-code-1 failures, unchanged mission config/telemetry, and successful normal runs afterward. Full-mission telemetry must be `Idle → Preparing → Failed`, with no deployment; invalid flight destinations must be rejected before liftoff. One validation case rejects unknown scenarios before any subprocess runs. Nine browser cases exercise all negative buttons and verify which run the chart represents. Another verifies unexpected success is highlighted in red, and one verifies that refreshing the isolated failed full-mission chart restores the saved successful mission.

Suite failure demos: `/run/cpp/failure` builds the opt-in `Drone_failure_demo` executable and runs it through a separate temporary CTest manifest. Its deliberately incorrect empty-fuel assertion should produce CTest exit code 8. `/run/python/failure` explicitly runs `dashboard/failure_demos/python_failure.py` with pytest and should produce exit code 1. The Python demo deliberately expects the real empty-fuel check to succeed. These two failing fixtures are excluded from normal suite collection and the 104-case inventory. Four passing verification cases (TC-101–104) test demo isolation and browser feedback.

## 9. CI/CD Pipeline

[embedded content: CI pipeline · 2 parallel jobs]

Both jobs run on every push and pull request. The first real run on GitHub caught a real bug neither local machine could: the python job's `dashboard_server` fixture hardcoded a path to a local virtualenv that doesn't exist on a fresh CI runner, which installs dependencies into the system Python instead — fixed by using `sys.executable` (whatever Python is actually running the test session) instead of a hardcoded path.

## 10. Known Limitations

- **MISRA**: cppcheck's "misra" addon implements MISRA C, not MISRA C++ — it doesn't understand `std::`, `nullptr`, or scoped enums, so most lines raise `misra-config` ("checking incomplete") instead of being properly analyzed. `scripts/misra_check.sh` reports a real pass/fail on `misra-c2012-*` rule violations but also prints how many lines went unchecked, rather than claiming full MISRA C++ verification. Real MISRA C++ checking needs commercial tooling (QAC, Parasoft, LDRA) not available here.
- **Docker**: not yet built. The posting names "support bring up of docker containers and software simulations" explicitly — this is the next planned addition.
- **Hardware-in-the-loop**: the five checks use software test doubles (stubs, a fake, mocks), not real sensor/actuator emulators. The `PowerSource` / `NavigationSystem` / `CommunicationsLink` interfaces are deliberately shaped so a real HIL backend could be substituted without changing any calling code — that substitution has not been built.
- **Static analysis** (`scripts/static_analysis.sh`) covers general correctness (cppcheck's warning/style/performance/portability checks) and is clean as of this writing, but is not a substitute for the MISRA gap above.

## 11. References

- Companion document: **Drone Flight Software — Program Design Document** (system purpose, architecture, user stories, requirements)
- Source repository: `Drone Flight Software` (local repository)
