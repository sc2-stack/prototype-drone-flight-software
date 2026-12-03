#pragma once

/**
 * @brief Opens the payload bay and releases the payload.
 *
 * Called exactly once, after the mission reaches PayloadReleased.
 */
void releasePayload();
