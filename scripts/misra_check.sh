#!/usr/bin/env bash
# Runs cppcheck's MISRA addon over src/ and fails if it finds any real
# misra-c2012-* rule violations. misra-config notices (cppcheck's parser
# failing to resolve a construct) are not treated as failures on their own.
#
# IMPORTANT CAVEAT: cppcheck's "misra" addon implements MISRA C, not
# MISRA C++. It does not understand std::, nullptr, enum class, or scoped
# enum values (MissionState::Flying), so most lines using them raise
# misra-config ("missing configuration, checking is incomplete, there can
# be false negatives") instead of being properly analyzed. A clean pass
# from this script means "no misra-c2012-* rule fired on the portion of
# the code the addon could actually parse" - it does NOT mean the whole
# codebase was verified against MISRA. The misra-config count printed
# below is the honest measure of how much went unchecked. Real MISRA C++
# verification needs commercial tooling (QAC, Parasoft, LDRA), which this
# project does not have access to.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${PROJECT_ROOT}/build"
COMPILE_COMMANDS="${BUILD_DIR}/compile_commands.json"

if [[ ! -f "${COMPILE_COMMANDS}" ]]; then
    echo "error: ${COMPILE_COMMANDS} not found. Configure the build first:" >&2
    echo "  cmake -S \"${PROJECT_ROOT}\" -B \"${BUILD_DIR}\" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON" >&2
    exit 1
fi

OUTPUT_FILE="$(mktemp)"
trap 'rm -f "${OUTPUT_FILE}"' EXIT

cppcheck \
    --addon=misra \
    --project="${COMPILE_COMMANDS}" \
    --suppress=missingIncludeSystem \
    -i "${BUILD_DIR}" \
    -i "${PROJECT_ROOT}/tests" \
    2>"${OUTPUT_FILE}" || true

cat "${OUTPUT_FILE}"

CONFIG_NOTICE_COUNT="$(grep -cE '\[misra-config\]' "${OUTPUT_FILE}" || true)"

if grep -qE '\[misra-c2012-[0-9]+\.[0-9]+\]' "${OUTPUT_FILE}"; then
    echo
    echo "MISRA check FAILED: rule violations found above." >&2
    exit 1
fi

echo
echo "MISRA check found no misra-c2012-* rule violations."
echo "NOTE: ${CONFIG_NOTICE_COUNT} lines raised misra-config and were not fully"
echo "analyzed (cppcheck's misra addon is MISRA C, not MISRA C++ - it does not"
echo "understand std::, nullptr, or scoped enums). This is NOT a full MISRA"
echo "C++ compliance verification; see scripts/static_analysis.sh for the"
echo "general static-analysis check that actually covers this C++ codebase."
