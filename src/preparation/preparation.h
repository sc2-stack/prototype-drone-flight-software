#pragma once

#include "config/config.h"

/**
 * @brief Runs the full pre-flight readiness review.
 *
 * Combines the fuel, diagnostics, power, navigation, and communications
 * checks. The mission may launch only if every check passes.
 *
 * @param config Mission configuration supplying each check's real inputs.
 * @return true only if fuel, diagnostics, power, navigation, and
 * communications all pass; false if any one of them fails.
 */
bool prepareForFlight(const MissionConfig& config);
