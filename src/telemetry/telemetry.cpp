#include "telemetry.h"
#include <sqlite3.h>
#include <iostream>

namespace
{
    const char* stateName(MissionState state)
    {
        switch (state)
        {
            case MissionState::Idle:            return "Idle";
            case MissionState::Preparing:        return "Preparing";
            case MissionState::Flying:           return "Flying";
            case MissionState::DestinationReached: return "DestinationReached";
            case MissionState::PayloadReleased:  return "PayloadReleased";
            case MissionState::Failed:           return "Failed";
        }
        return "Unknown";
    }
}

TelemetryLog::TelemetryLog(const char* dbPath) : db(nullptr)
{
    if (sqlite3_open(dbPath, &db) != SQLITE_OK)
    {
        std::cout << "Failed to open telemetry database: " << sqlite3_errmsg(db) << "\n";
        return;
    }

    const bool legacy = sqlite3_table_column_metadata(db, "main", "telemetry", "altitude",
        nullptr, nullptr, nullptr, nullptr, nullptr) == SQLITE_OK;
    if (legacy && sqlite3_exec(db,
        "BEGIN IMMEDIATE; ALTER TABLE telemetry RENAME TO telemetry_altitude_legacy;",
        nullptr, nullptr, nullptr) != SQLITE_OK)
    {
        std::cout << "Failed to archive altitude telemetry: " << sqlite3_errmsg(db) << "\n";
        if (sqlite3_exec(db, "ROLLBACK;", nullptr, nullptr, nullptr) != SQLITE_OK)
        {
            std::cout << "Failed to roll back telemetry migration.\n";
        }
        return;
    }

    const char* createTable =
        "CREATE TABLE IF NOT EXISTS telemetry ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "state TEXT NOT NULL, "
        "x REAL NOT NULL, "
        "y REAL NOT NULL, "
        "deployed TEXT NOT NULL);";

    if (sqlite3_exec(db, createTable, nullptr, nullptr, nullptr) != SQLITE_OK)
    {
        std::cout << "Failed to create telemetry table: " << sqlite3_errmsg(db) << "\n";
        if (legacy && sqlite3_exec(db, "ROLLBACK;", nullptr, nullptr, nullptr) != SQLITE_OK)
        {
            std::cout << "Failed to roll back telemetry migration.\n";
        }
        return;
    }
    if (legacy && sqlite3_exec(db, "COMMIT;", nullptr, nullptr, nullptr) != SQLITE_OK)
    {
        std::cout << "Failed to commit telemetry migration: " << sqlite3_errmsg(db) << "\n";
        if (sqlite3_exec(db, "ROLLBACK;", nullptr, nullptr, nullptr) != SQLITE_OK)
        {
            std::cout << "Failed to roll back telemetry migration.\n";
        }
    }
}

TelemetryLog::~TelemetryLog()
{
    // Best effort: a destructor can't throw or return an error, and by the
    // time logState() finishes, every statement has already been finalized,
    // so sqlite3_close() failing here (SQLITE_BUSY) isn't expected. Report
    // it if it somehow still happens, since that's all a destructor can do.
    if (sqlite3_close(db) != SQLITE_OK)
    {
        std::cout << "Failed to close telemetry database: " << sqlite3_errmsg(db) << "\n";
    }
}

void TelemetryLog::logState(MissionState state, Position position)
{
    const char* sql = "INSERT INTO telemetry (state, x, y, deployed) VALUES (?, ?, ?, ?);";
    sqlite3_stmt* stmt = nullptr;

    if (sqlite3_prepare_v2(db, sql, -1, &stmt, nullptr) != SQLITE_OK)
    {
        std::cout << "Failed to prepare telemetry insert: " << sqlite3_errmsg(db) << "\n";
        return;
    }

    const char* name = stateName(state);
    const char* deployed = (state == MissionState::PayloadReleased) ? "true" : "false";

    // SQLITE_STATIC is correct here, not SQLITE_TRANSIENT: both name and
    // deployed point at static string literals with program lifetime, so
    // SQLite never needs to copy them.
    bool bindsOk = sqlite3_bind_text(stmt, 1, name, -1, SQLITE_STATIC) == SQLITE_OK;
    bindsOk = bindsOk && sqlite3_bind_double(stmt, 2, position.x) == SQLITE_OK;
    bindsOk = bindsOk && sqlite3_bind_double(stmt, 3, position.y) == SQLITE_OK;
    bindsOk = bindsOk && sqlite3_bind_text(stmt, 4, deployed, -1, SQLITE_STATIC) == SQLITE_OK;

    if (!bindsOk)
    {
        std::cout << "Failed to bind telemetry values: " << sqlite3_errmsg(db) << "\n";
        sqlite3_finalize(stmt);
        return;
    }

    if (sqlite3_step(stmt) != SQLITE_DONE)
    {
        std::cout << "Failed to write telemetry row: " << sqlite3_errmsg(db) << "\n";
    }

    sqlite3_finalize(stmt);
}
