#pragma once

#include "flight/position.h"

/**
 * @brief Mission parameters read from a config file.
 *
 * Missing fuel/status fields default to 0.0 / false. Missing or malformed
 * destination coordinates are NaN and are rejected before execution.
 * Coordinates are local x/y meters from the launch origin, not GPS degrees.
 */
struct MissionConfig
{
    double fuelLevel;
    Position destination;
    // Aggregate simulated Z-BAT avionics/flight-control/propulsion readiness.
    bool diagnosticsOk;
    bool powerOk;
    bool navigationOk;
    bool communicationsOk;

    /**
     * @brief Prints every field to standard output, one per line.
     */
    void print() const;
};

/**
 * @brief Reads mission parameters from a simple key=value config file.
 *
 * Unrecognized keys are ignored. If the file can't be opened, every field
 * is returned at its fail-safe default instead. Numeric values must be finite
 * and fully parsed. A malformed destination
 * coordinate is invalidated, including after a previous valid assignment.
 * Both destinationX and destinationY must be supplied.
 *
 * @param filename Path to the config file (e.g. "mission.cfg").
 * @return The parsed MissionConfig, or the all-fail-safe default if the
 * file couldn't be opened.
 */
MissionConfig loadConfig(const char* filename);
