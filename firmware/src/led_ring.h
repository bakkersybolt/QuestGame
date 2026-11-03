#pragma once

#include "gps_ring.h"

// The SK6812 ring of 8 leds on GPIO 18 (RMT), powered from the battery voltage. Off unless a test or a later
// game state turns it on. Brightness is capped at 20 % here (aansluitschema.md §5: max ~50 %, normally 20 %).
// It cannot check itself: test it with `test_led_ring`.
namespace led_ring {

void begin();
void maintain();
/** Runs a colour around the ring for `seconds` (1-10, also limited here), then turns it off. */
void runTest(int seconds);

// Satellite test (gps_test): a bit brighter (40 %) to be visible outside; a ring test in between wins.
void beginGpsTest();
void showGps(const gps_ring::Color* leds);  // gps_ring::LEDS colours
void endGpsTest();

}  // namespace led_ring
