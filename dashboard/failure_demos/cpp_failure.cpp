#include <gtest/gtest.h>
#include "preparation/fuel.h"

// Deliberately incorrect expectation for the dashboard's opt-in failure demo.
// This executable is excluded from the default build and normal CTest suite.
TEST(FailureDemo, EmptyFuelPassesIntentionally)
{
    EXPECT_TRUE(hasFuel(0.0))
        << "Intentional failure demo: an empty tank cannot pass the fuel check.";
}
