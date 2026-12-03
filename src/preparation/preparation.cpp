#include "preparation.h"
#include "fuel.h"
#include "diagnostics.h"
#include "power.h"
#include "navigation.h"
#include "communications.h"
#include <iostream>

bool prepareForFlight(const MissionConfig& config)
{
    bool fuelLoaded = checkFuel(config.fuelLevel);
    bool diagnosticsPassed = checkDiagnostics(config.diagnosticsOk);
    BatteryPowerSource batterySource(config.powerOk);
    bool powerOnline = checkPower(batterySource);
    GpsNavigationSystem gpsSystem(config.navigationOk);
    bool navigationLocked = checkNavigation(gpsSystem);
    RadioCommunicationsLink radioLink(config.communicationsOk);
    bool communicationsLinked = checkCommunicationsLink(radioLink);

    bool ready = fuelLoaded && diagnosticsPassed && powerOnline && navigationLocked && communicationsLinked;

    if (ready)
    {
        std::cout << "Drone is ready.\n";
    }
    else
    {
        std::cout << "Drone is NOT ready.\n";
    }

    return ready;
}
