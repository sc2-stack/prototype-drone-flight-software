#include "deployment.h"
#include "preparation/power.h"
#include "preparation/navigation.h"
#include "preparation/communications.h"
#include <iostream>

bool readyToDeploy(const MissionConfig& config)
{
    BatteryPowerSource batterySource(config.powerOk);
    bool powerOnline = checkPower(batterySource);

    GpsNavigationSystem gpsSystem(config.navigationOk);
    bool navigationLocked = checkNavigation(gpsSystem);

    RadioCommunicationsLink radioLink(config.communicationsOk);
    bool communicationsLinked = checkCommunicationsLink(radioLink);

    bool ready = powerOnline && navigationLocked && communicationsLinked;

    if (ready)
    {
        std::cout << "Deployment systems check passed.\n";
    }
    else
    {
        std::cout << "Deployment systems check FAILED.\n";
    }

    return ready;
}
