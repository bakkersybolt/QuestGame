#pragma once

#include <stddef.h>
#include <stdint.h>

// The satellite test on the led ring, free of Arduino code (native tests in test/test_gps_test/):
//   led 0      red while the test runs; blinking when the GPS does not answer
//   led 1-7    one green led per used satellite (more than 7 satellites: all 7 green)
namespace gps_ring {

enum class Color : uint8_t { Off, Red, Green };

constexpr int LEDS = 8;
constexpr int MAX_SHOWN = LEDS - 1;

/** Fills `out[LEDS]`. `blinkOn` alternates every half second (only used when the GPS does not work). */
void pattern(int satellites, bool gpsWorking, bool blinkOn, Color out[LEDS]);

/** The result for the app, e.g. "test: max 6 satellieten, eerste na 2:15". */
void formatResult(char* buf, size_t size, int maxSatellites, int32_t firstFixSeconds, int minutes);

}  // namespace gps_ring
