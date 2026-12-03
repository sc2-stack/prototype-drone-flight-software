#pragma once

/**
 * @brief Decides whether a given fuel reading counts as having fuel.
 * @param fuelLevel Fuel quantity reading.
 * @return true if fuelLevel is strictly greater than 0.0, false otherwise.
 */
bool hasFuel(double fuelLevel);

/**
 * @brief Runs the fuel check as part of pre-flight preparation.
 *
 * Prints a status line, then delegates the actual decision to hasFuel().
 *
 * @param fuelLevel Fuel quantity reading to check.
 * @return Result of hasFuel(fuelLevel).
 */
bool checkFuel(double fuelLevel);
