#include "navigation.h"
#include <iostream>

GpsNavigationSystem::GpsNavigationSystem(bool locked) : locked(locked)
{
}

bool GpsNavigationSystem::isLocked()
{
    return locked;
}

bool checkNavigation(NavigationSystem& system)
{
    std::cout << "Checking navigation...\n";
    return system.isLocked();
}
