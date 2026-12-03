#pragma once

/**
 * @brief Interface for anything that can report navigation lock status.
 *
 * Implemented by GpsNavigationSystem in production and by
 * MockNavigationSystem in tests.
 */
class NavigationSystem
{
public:
    virtual ~NavigationSystem() = default;

    /**
     * @brief Reports whether navigation has an acquired lock.
     * @return true if locked, false otherwise.
     */
    virtual bool isLocked() = 0;
};

/**
 * @brief Production NavigationSystem backed by a configured locked flag.
 */
class GpsNavigationSystem : public NavigationSystem
{
public:
    /**
     * @brief Constructs a GpsNavigationSystem with a fixed status.
     * @param locked Status this system will report from isLocked().
     */
    explicit GpsNavigationSystem(bool locked);

    bool isLocked() override;

private:
    bool locked;
};

/**
 * @brief Runs the navigation check as part of pre-flight/pre-deployment review.
 *
 * Prints a status line, then queries system for the real answer.
 *
 * @param system Navigation system to query (real or test double).
 * @return Result of system.isLocked().
 */
bool checkNavigation(NavigationSystem& system);
