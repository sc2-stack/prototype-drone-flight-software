#!/usr/bin/env bash
# Static analysis gate for src/, run in CI and locally.
#
# Note: this is NOT a MISRA C++ check. cppcheck's bundled "misra" addon is
# for MISRA C, not MISRA C++ - it doesn't understand std:: or nullptr, and
# produces dozens of "misra-config" false positives on real C++ code rather
# than genuine findings. Real MISRA C++ checking needs commercial tooling
# (QAC, Parasoft, LDRA) that isn't available here. This runs cppcheck's own
# general checks instead, which are real and useful on their own.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cppcheck \
    --enable=warning,style,performance,portability \
    --error-exitcode=1 \
    --suppress=missingIncludeSystem \
    --std=c++20 \
    -I "$PROJECT_ROOT/src" \
    "$PROJECT_ROOT/src"
