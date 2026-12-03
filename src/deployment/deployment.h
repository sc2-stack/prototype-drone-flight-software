#pragma once

#include "config/config.h"

/**
 * @brief Runs the deployment readiness review.
 *
 * Rechecks power, navigation, and communications immediately before
 * payload release. Fuel and diagnostics are not rechecked here: they're
 * only relevant to the original launch decision, not to deployment.
 *
 * @param config Mission configuration supplying each check's real inputs.
 * @return true only if power, navigation, and communications all pass;
 * false if any one of them fails.
 */
bool readyToDeploy(const MissionConfig& config);
