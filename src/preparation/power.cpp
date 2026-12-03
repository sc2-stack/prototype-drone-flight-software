#include "power.h"
#include <iostream>

BatteryPowerSource::BatteryPowerSource(bool online) : online(online)
{
}

bool BatteryPowerSource::isOnline()
{
    return online;
}

bool checkPower(PowerSource& source)
{
    std::cout << "Checking power...\n";
    return source.isOnline();
}
