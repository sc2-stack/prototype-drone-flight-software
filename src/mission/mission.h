#pragma once

#include "flight/position.h"

/**
 * @brief The mission's current phase.
 *
 * PayloadReleased and Failed are terminal: step() never leaves either
 * one once entered.
 */
enum class MissionState
{
    Idle,
    Preparing,
    Flying,
    DestinationReached,
    PayloadReleased,
    Failed
};

/**
 * @brief Pure transition function for the mission state machine.
 *
 * Decides the next MissionState from the current one and the relevant
 * inputs. Performs no I/O and has no side effects, so it can be tested
 * in isolation from the real checks, printing, and hardware it stands in
 * for.
 *
 * @param current Current mission state.
 * @param prepReady Result of prepareForFlight(); only consulted from Preparing.
 * @param position Current coordinates in meters; only consulted from Flying.
 * @param destination Coordinates that count as having arrived; only
 * consulted from Flying.
 * @param deploymentReady Result of readyToDeploy(); only consulted from
 * DestinationReached.
 * @return The next MissionState.
 */
MissionState step(MissionState current, bool prepReady, Position position, Position destination, bool deploymentReady);
