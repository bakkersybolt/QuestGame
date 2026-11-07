#include "compass_ring.h"

#include <math.h>

#include "compass_math.h"

namespace compass_ring {

namespace {

uint8_t scale(uint8_t value, float factor) {
    float v = value * factor + 0.5f;
    return static_cast<uint8_t>(v > 255.0f ? 255.0f : (v < 0 ? 0 : v));
}

Rgb dim(Rgb c, float factor) {
    return {scale(c.r, factor), scale(c.g, factor), scale(c.b, factor)};
}

void fill(Rgb color, Rgb out[LEDS]) {
    for (int i = 0; i < LEDS; i++) out[i] = color;
}

}  // namespace

View choose(const State& s) {
    if (s.calibrating) return View::Calibrating;
    if (s.aligning) return View::Aligning;
    if (s.unlinked || s.mode == Mode::Off) return View::None;
    if (s.mode == Mode::North) return s.headingKnown ? View::North : View::Searching;
    if (!s.fix) return View::Searching;
    if (s.distanceM <= s.radiusM) return View::Arrived;
    return s.headingKnown ? View::Target : View::Searching;
}

void needleWeights(float relDeg, const Layout& layout, float out[LEDS]) {
    for (int i = 0; i < LEDS; i++) out[i] = 0;
    if (!isfinite(relDeg)) return;
    // Angle measured from led 0, in the direction the leds are numbered
    float fromLed0 = compass_math::wrap360(relDeg - layout.led0Deg);
    if (!layout.clockwise) fromLed0 = compass_math::wrap360(-fromLed0);
    float pos = fromLed0 / LED_STEP_DEG;  // 0..8
    int first = static_cast<int>(floorf(pos));
    float frac = pos - first;
    first %= LEDS;
    out[first] += 1.0f - frac;
    out[(first + 1) % LEDS] += frac;
}

void needle(float relDeg, Rgb color, const Layout& layout, Rgb out[LEDS]) {
    float w[LEDS];
    needleWeights(relDeg, layout, w);
    for (int i = 0; i < LEDS; i++) out[i] = dim(color, w[i]);
}

void north(float headingDeg, const Layout& layout, Rgb out[LEDS]) {
    needle(compass_math::wrap360(-headingDeg), ICE_BLUE, layout, out);
}

void target(float headingDeg, float bearingDeg, const Layout& layout, Rgb out[LEDS]) {
    needle(compass_math::wrap360(bearingDeg - headingDeg), GOLD, layout, out);
}

void searching(unsigned long ms, Rgb color, Rgb out[LEDS]) {
    fill(OFF, out);
    out[(ms / SEARCH_STEP_MS) % LEDS] = color;
}

void arrived(unsigned long ms, Rgb out[LEDS]) {
    // Triangle wave: 0 -> 1 -> 0 over one period, mapped onto 15 %..100 %
    float phase = static_cast<float>(ms % ARRIVED_PERIOD_MS) / ARRIVED_PERIOD_MS;
    float tri = phase < 0.5f ? phase * 2.0f : (1.0f - phase) * 2.0f;
    fill(dim(GREEN, 0.15f + 0.85f * tri), out);
}

void aligning(Rgb out[LEDS]) {
    fill(OFF, out);
    out[0] = ALIGN;
}

void calibrating(float fraction, unsigned long ms, Rgb out[LEDS]) {
    fill(OFF, out);
    if (!(fraction > 0)) fraction = 0;
    if (fraction > 1) fraction = 1;
    int done = static_cast<int>(fraction * LEDS);
    for (int i = 0; i < done; i++) out[i] = CALIBRATE;
    if (done < LEDS && (ms / 250) % 2 == 0) out[done] = dim(CALIBRATE, 0.4f);
}

}  // namespace compass_ring
