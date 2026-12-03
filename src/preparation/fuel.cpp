#include "fuel.h"
#include <iostream>

bool hasFuel(double fuelLevel)
{
    return fuelLevel > 0.0;
}

bool checkFuel(double fuelLevel)
{
    std::cout << "Checking fuel...\n";
    return hasFuel(fuelLevel);
}
