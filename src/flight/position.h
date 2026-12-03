#pragma once

/** @brief Local Cartesian coordinates in meters, relative to the launch point. */
struct Position
{
    double x;
    double y;
};

/** @brief Maximum supported distance from launch, in meters. */
inline constexpr double kMaxDestinationDistance = 10000.0;

/**
 * @brief Checks whether both coordinates are finite.
 * @param position Position to validate.
 * @return true when both coordinates are finite.
 */
bool isFinitePosition(Position position);

/**
 * @brief Checks that a destination is finite and within simulation range.
 * @param destination Destination relative to (0, 0).
 * @return true if the destination is within 10,000 meters of launch.
 */
bool isValidDestination(Position destination);

/**
 * @brief Checks whether both coordinates match the destination exactly.
 * @param position Current position.
 * @param destination Target position.
 * @return true when both finite positions match.
 */
bool hasReachedDestination(Position position, Position destination);

/**
 * @brief Moves along a straight line, clamping the final step to the target.
 * @param position Current position in meters.
 * @param destination Target position in meters.
 * @param distance Maximum distance to travel this tick, in meters.
 * @return Updated position; unchanged for invalid inputs or nonpositive distance.
 */
Position moveToward(Position position, Position destination, double distance);

/**
 * @brief Prints the current x and y coordinates in meters.
 * @param position Position to report.
 */
void printPosition(Position position);
