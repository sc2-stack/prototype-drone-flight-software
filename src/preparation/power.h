#pragma once

/**
 * @brief Interface for anything that can report whether power is online.
 *
 * Implemented by BatteryPowerSource in production and by MockPowerSource
 * in tests.
 */
class PowerSource
{
public:
    virtual ~PowerSource() = default;

    /**
     * @brief Reports the current power status.
     * @return true if power is online, false otherwise.
     */
    virtual bool isOnline() = 0;
};

/**
 * @brief Production PowerSource backed by a configured online/offline flag.
 */
class BatteryPowerSource : public PowerSource
{
public:
    /**
     * @brief Constructs a BatteryPowerSource with a fixed status.
     * @param online Status this source will report from isOnline().
     */
    explicit BatteryPowerSource(bool online);

    bool isOnline() override;

private:
    bool online;
};

/**
 * @brief Runs the power check as part of pre-flight/pre-deployment review.
 *
 * Prints a status line, then queries source for the real answer.
 *
 * @param source Power source to query (real or test double).
 * @return Result of source.isOnline().
 */
bool checkPower(PowerSource& source);
