cmake_minimum_required(VERSION 3.20)
project(Drone LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# Keep the runtime configuration available when launching from the build directory.
configure_file(mission.cfg mission.cfg COPYONLY)

# --- main program ---
add_executable(Drone
    src/main.cpp
    src/flight/position.cpp
    src/flight/flight.cpp
    src/preparation/preparation.cpp
    src/preparation/fuel.cpp
    src/preparation/diagnostics.cpp
    src/preparation/power.cpp
    src/preparation/navigation.cpp
    src/preparation/communications.cpp
    src/payload/payload.cpp
    src/mission/mission.cpp
    src/config/config.cpp
    src/telemetry/telemetry.cpp
    src/deployment/deployment.cpp
)
target_include_directories(Drone PRIVATE src)
target_compile_options(Drone PRIVATE -Wall -Wextra -Werror)
target_link_libraries(Drone PRIVATE sqlite3)

# --- GoogleTest ---
include(FetchContent)
FetchContent_Declare(
  googletest
  URL https://github.com/google/googletest/archive/refs/tags/v1.17.0.zip
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE
)
FetchContent_MakeAvailable(googletest)

# --- tests ---
enable_testing()
add_executable(Drone_tests
    tests/tests.cpp
    src/flight/position.cpp
    src/mission/mission.cpp
    src/preparation/preparation.cpp
    src/preparation/fuel.cpp
    src/preparation/diagnostics.cpp
    src/preparation/communications.cpp
    src/preparation/power.cpp
    src/preparation/navigation.cpp
    src/config/config.cpp
    src/telemetry/telemetry.cpp
    src/deployment/deployment.cpp
)
target_include_directories(Drone_tests PRIVATE src)
target_compile_options(Drone_tests PRIVATE -Wall -Wextra -Werror)
target_link_libraries(Drone_tests PRIVATE gtest_main gmock sqlite3)

include(GoogleTest)
gtest_discover_tests(Drone_tests WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})

# Opt-in dashboard failure demo. It never participates in the default build
# or normal CTest discovery, so intentional assertions cannot break CI.
add_executable(Drone_failure_demo EXCLUDE_FROM_ALL
    dashboard/failure_demos/cpp_failure.cpp
    src/preparation/fuel.cpp
)
target_include_directories(Drone_failure_demo PRIVATE src)
target_compile_options(Drone_failure_demo PRIVATE -Wall -Wextra -Werror)
target_link_libraries(Drone_failure_demo PRIVATE gtest_main)

# --- static analysis (MISRA via cppcheck) ---
find_program(CPPCHECK_EXECUTABLE cppcheck)
if(CPPCHECK_EXECUTABLE)
    add_custom_target(misra
        COMMAND ${CMAKE_SOURCE_DIR}/scripts/misra_check.sh
        WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
        COMMENT "Running cppcheck MISRA addon over src/"
        VERBATIM
    )
endif()
