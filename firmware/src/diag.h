#pragma once

// Diagnosis per part (command `diag`): while on, a diag message about that part every second on
// devices/<id>/diag (QoS 0, not retained, never stored; the backend keeps it in its message journal for the Debug
// tab). For the GPS this also turns on reading the NMEA sentences, which leave the device only without position
// (lib/nmea). A diagnosis always ends by itself: after `seconds` (at most DIAG_SECONDS_MAX) or with `seconds: 0`.
namespace diag {

/** Starts (or restarts) the diagnosis of one part (a DIAG_COMPONENT_* id); seconds 0 stops it. */
void start(const char* component, int seconds);
/** Call from loop(): publishes when due and ends a diagnosis when its time is up. */
void maintain();

}  // namespace diag
