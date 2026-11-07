#pragma once

#include <stdint.h>

// The compass on the led ring, free of Arduino code (native tests in test/test_compass/):
//   North         ice blue needle towards geographic north
//   Target        gold needle towards the target
//   Searching     no GPS fix (or no heading yet): one faint led of the needle colour runs around
//   Arrived       within the radius: the whole ring pulses green
//   Calibrating   the ring fills up in white-blue as the calibration time passes
//   Aligning      only led 0 burns (align_ring): the user turns the tube until it points north
// A needle direction usually falls between two leds (8 leds = 45 degrees apart): the brightness is shared between
// them. Angles are clockwise seen from the head (from above). After align_ring the heading is that of led 0 and the
// layout is {0, RING_CLOCKWISE}; without an alignment it is the heading of +x of a flat board and the layout is
// {RING_LED0_DEG, RING_CLOCKWISE} (pins.h).
namespace compass_ring {

constexpr int LEDS = 8;
constexpr float LED_STEP_DEG = 360.0f / LEDS;
constexpr unsigned long SEARCH_STEP_MS = 200;    // the faint led moves on one led every 200 ms
constexpr unsigned long ARRIVED_PERIOD_MS = 1200;  // one green pulse

struct Rgb {
    uint8_t r, g, b;
    bool operator==(const Rgb& o) const { return r == o.r && g == o.g && b == o.b; }
    bool operator!=(const Rgb& o) const { return !(*this == o); }
};

// Colours before the brightness cap of led_ring (20 %)
constexpr Rgb OFF = {0, 0, 0};
constexpr Rgb ICE_BLUE = {90, 200, 255};
constexpr Rgb GOLD = {255, 170, 20};
constexpr Rgb FAINT_GOLD = {50, 33, 4};
constexpr Rgb FAINT_ICE_BLUE = {18, 40, 51};
constexpr Rgb GREEN = {0, 255, 40};
constexpr Rgb CALIBRATE = {120, 160, 255};
constexpr Rgb ALIGN = {255, 255, 255};

/**
 * How the ring sits against the heading: angle of led 0 clockwise from the direction the heading belongs to (+x
 * of the board, or led 0 itself after align_ring: 0) and whether the led numbers run clockwise seen from the head.
 */
struct Layout {
    float led0Deg;
    bool clockwise;
};

enum class Mode { Off, North, Target };  // the modes of the topic `compass`

/** What the compass shows on the ring; None = the head keeps the ring. */
enum class View { None, Calibrating, Aligning, North, Target, Searching, Arrived };

struct State {
    Mode mode;
    bool calibrating;
    bool aligning;      // align_ring between start and confirm/cancel
    bool unlinked;      // the head blinks red: wins over the compass (not over a calibration)
    bool headingKnown;  // the magnetometer gives a heading
    bool fix;           // a recent GPS position (only needed for Target)
    double distanceM;   // to the target, valid with `fix`
    int radiusM;        // arrival radius of the target
};

/**
 * The choice of view. Order: calibration > alignment > unlinked (head) > compass > head (Off). Without a heading the
 * needle has nothing to point with: Searching. Within the radius: Arrived, also without a heading.
 */
View choose(const State& s);

/** Brightness factor (0..1) of every led for a needle at `relDeg` (clockwise from the heading): two leds share it. */
void needleWeights(float relDeg, const Layout& layout, float out[LEDS]);

/** A needle of `color` at `relDeg` (clockwise from the heading direction). */
void needle(float relDeg, Rgb color, const Layout& layout, Rgb out[LEDS]);
/** North: `headingDeg` is the true heading (of led 0 or +x); the needle points to 360 - heading. */
void north(float headingDeg, const Layout& layout, Rgb out[LEDS]);
/** Target: gold needle at bearing - heading. */
void target(float headingDeg, float bearingDeg, const Layout& layout, Rgb out[LEDS]);
/** No fix (or no heading): one faint led of `color` runs around, `ms` since the start. */
void searching(unsigned long ms, Rgb color, Rgb out[LEDS]);
/** Within the radius: all leds green, brightness pulsing between ~15 % and 100 %. */
void arrived(unsigned long ms, Rgb out[LEDS]);
/** Alignment: only led 0 burns, so the user can point it north. */
void aligning(Rgb out[LEDS]);
/** Calibration progress (0..1): leds fill up one by one in the order of the ring, the next one blinks. */
void calibrating(float fraction, unsigned long ms, Rgb out[LEDS]);

}  // namespace compass_ring
