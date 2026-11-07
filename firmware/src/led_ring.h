#pragma once

#include "compass_ring.h"
#include "gps_ring.h"
#include "head.h"

// The SK6812 ring of 8 leds on GPIO 18 (RMT), powered from the battery voltage. Shows the head (head.cpp,
// the colour of the mode) or the compass needle (compass.cpp) unless a test runs. Brightness is capped at 20 % here (aansluitschema.md §5: max ~50 %, normally 20 %).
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

/**
 * Command `signal` contact: flashes 4x in `color` (head::signalPattern), then the ring goes back to what it had.
 * Over unlinked, compass and head; a test running at the same time wins (the flashes are not shown).
 */
void startSignal(const head::Rgb& color);
/** The log store is full (storage_full): a short orange flash every 4 s over unlinked, compass and head. */
void setStorageFull(bool full);

/**
 * True while a ring test or the satellite test owns the ring, or a signal or the storage-full flash is on: head
 * and compass then wait and paint again once it is given back.
 */
bool busy();
/** Paints the head (head::LEDS colours); false (nothing painted) while busy(). */
bool paintHead(const head::Rgb* leds);
/**
 * Paints the compass (compass_ring::LEDS colours); false (nothing painted) while busy(). Who gets the ring
 * between head and compass is decided by `compass` (compass::ownsRing()). The order is tests > calibration >
 * alignment > signal > storage full > unlinked > compass > head; commands.cpp holds a signal back during
 * calibration and alignment.
 */
bool paintCompass(const compass_ring::Rgb* leds);

}  // namespace led_ring
