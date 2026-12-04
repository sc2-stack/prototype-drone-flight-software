#include "diagnostics.h"
#include <iostream>

bool checkDiagnostics(bool diagnosticsOk)
{
    std::cout << "Checking Z-BAT preflight diagnostics (simulated)...\n";
    std::cout << "Readiness scope: avionics, flight controls, and propulsion/thrust vectoring.\n";
    std::cout << "Aggregate configured result: " << (diagnosticsOk ? "PASS" : "FAIL") << "\n";
    return diagnosticsOk;
}
