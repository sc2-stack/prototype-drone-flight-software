# Conventions

- One subsystem per folder under `src/` (`flight/`, `preparation/`, `payload/`), each with a public header and a matching `.cpp`.
- Functions are `camelCase`, types are `PascalCase`.
- Headers use `#pragma once`, no legacy include guards.
- No exceptions, no dynamic allocation in flight code — everything here is value types and fixed-size operations.
- Warnings are errors (`-Wall -Wextra -Werror`) for the `Drone` and `Drone_tests` targets. Third-party code (GoogleTest) is exempt.
- Logic that can be tested without side effects (like `moveToward`) is kept separate from logic that prints — pure functions go in `tests/`, printing functions don't need coverage.
- Every function declared in a header, and every test-double class in `tests/tests.cpp`, gets a Doxygen-style `/** @brief ... */` comment documenting what it does, its `@param`s, and its `@return` — documented at the declaration, not the implementation. Every test case documents its priority (P0/P1/P2) plus entry and exit criteria, directly above the `TEST(...)`.
