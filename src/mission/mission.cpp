#include "mission.h"

MissionState step(MissionState current, bool prepReady, Position position, Position destination, bool deploymentReady)
{
    switch (current)
    {
        case MissionState::Idle:
            return MissionState::Preparing;

        case MissionState::Preparing:
            return prepReady ? MissionState::Flying : MissionState::Failed;

        case MissionState::Flying:
            if (!isFinitePosition(position) || !isValidDestination(destination))
            {
                return MissionState::Failed;
            }
            return hasReachedDestination(position, destination) ? MissionState::DestinationReached : MissionState::Flying;

        case MissionState::DestinationReached:
            return deploymentReady ? MissionState::PayloadReleased : MissionState::Failed;

        case MissionState::PayloadReleased:
            return MissionState::PayloadReleased;

        case MissionState::Failed:
            return MissionState::Failed;
    }

    return MissionState::Failed;
}
