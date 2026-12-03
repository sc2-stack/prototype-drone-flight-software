#pragma once

#include "mission/mission.h"

struct sqlite3;

/**
 * @brief Writes one row per mission state/position to a real SQLite database.
 *
 * Opens (creating if necessary) the database on construction and closes it
 * on destruction; callers never need to close it manually.
 */
class TelemetryLog
{
public:
    /**
     * @brief Opens dbPath and creates coordinate telemetry; archives an old altitude
     * table as telemetry_altitude_legacy in a transaction.
     * @param dbPath Path to the SQLite database file.
     */
    explicit TelemetryLog(const char* dbPath);

    /**
     * @brief Closes the underlying database connection.
     */
    ~TelemetryLog();

    /**
     * @brief Inserts one telemetry row.
     *
     * The deployed column is derived from state: true only when state is
     * MissionState::PayloadReleased.
     *
     * @param state Mission state at the time of logging.
     * @param position Coordinates in meters at the time of logging.
     */
    void logState(MissionState state, Position position);

private:
    sqlite3* db;
};
