#include "position.h"
#include <cmath>
#include <iostream>

bool isFinitePosition(Position position)
{
    return std::isfinite(position.x) && std::isfinite(position.y);
}

bool isValidDestination(Position destination)
{
    return isFinitePosition(destination)
        && std::hypot(destination.x, destination.y) <= kMaxDestinationDistance;
}

bool hasReachedDestination(Position position, Position destination)
{
    return isFinitePosition(position) && isFinitePosition(destination)
        && position.x == destination.x && position.y == destination.y;
}

Position moveToward(Position position, Position destination, double distance)
{
    if (!isFinitePosition(position) || !isFinitePosition(destination)
        || !std::isfinite(distance) || distance <= 0.0)
    {
        return position;
    }
    const double dx = destination.x - position.x;
    const double dy = destination.y - position.y;
    const double remaining = std::hypot(dx, dy);
    if (!std::isfinite(remaining))
    {
        return position;
    }
    if (remaining <= distance)
    {
        return destination;
    }
    return {position.x + (dx / remaining) * distance,
            position.y + (dy / remaining) * distance};
}

void printPosition(Position position)
{
    std::cout << "Position: (" << position.x << ", " << position.y << ") m\n";
}
