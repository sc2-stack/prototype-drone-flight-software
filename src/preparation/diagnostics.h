#pragma once

/**
 * @brief Reports simulated Z-BAT preflight diagnostics readiness.
 *
 * Represents an aggregate readiness result for avionics, flight controls,
 * and propulsion/thrust-vectoring systems. These categories are inspired
 * by the Z-BAT concept; no sensors, actuators, or engine hardware are queried.
 * Each category shares the single configured result, not an independent test.
 * Power, navigation, and communications remain separate preflight checks.
 *
 * @param diagnosticsOk Aggregate simulated readiness result from MissionConfig.
 * @return diagnosticsOk, unchanged; false blocks preflight preparation.
 */
bool checkDiagnostics(bool diagnosticsOk);
