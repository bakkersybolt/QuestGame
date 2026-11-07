#pragma once

#include <stdint.h>
#include <string.h>

#include "contract.h"

// The head of the communicator: the led ring shows the `mode` the backend publishes (retained topic `mode`).
//   unlinked    blinks red (on/off, 1.1 s per blink)
//   low_energy  calm grey with a faint golden rim (every other led pale gold)
//   connected   soft white (for now; later the colour of the buddy)
// The mode is kept in NVS (config_store), so the head is right at power-on without wifi; without a stored
// value it is `unlinked`. Tests on the ring (test_led_ring, test_gps) win for as long as they run, and the compass
// (compass.cpp: needle, calibration) takes the ring when it is on, except while unlinked blinks red.
// The pure part below (pattern, phrase per change) has no Arduino code and is tested natively (test/test_head/).
namespace head {

enum class Mode { Unlinked, LowEnergy, Connected };

void begin();     // loads the stored mode (after led_ring::begin)
void maintain();  // paints the ring when the picture changes; never blocks
/**
 * Sets the mode from the topic `mode` (an unknown value counts as unlinked). True when it differs from the
 * current one: then it is stored in NVS and the caller lets the voice speak. The same value again (retained,
 * after a reconnect) gives false.
 */
bool setMode(const char* value);
Mode mode();

struct Rgb {
    uint8_t r, g, b;
    bool operator==(const Rgb& o) const { return r == o.r && g == o.g && b == o.b; }
    bool operator!=(const Rgb& o) const { return !(*this == o); }
};

constexpr int LEDS = 8;
constexpr unsigned long BLINK_PERIOD_MS = 1100;
constexpr unsigned long BLINK_ON_MS = 550;

// Colours before the brightness cap of led_ring (20 %): what the eye sees is about a fifth
constexpr Rgb RED = {255, 0, 0};
constexpr Rgb OFF = {0, 0, 0};
constexpr Rgb GREY = {70, 70, 70};
constexpr Rgb GOLD = {120, 96, 30};
constexpr Rgb SOFT_WHITE = {110, 110, 100};

/** Reads a mode of the contract; anything else (also nullptr) counts as unlinked. */
inline Mode parse(const char* value) {
    if (value != nullptr) {
        if (strcmp(value, contract::MODE_LOW_ENERGY) == 0) return Mode::LowEnergy;
        if (strcmp(value, contract::MODE_CONNECTED) == 0) return Mode::Connected;
    }
    return Mode::Unlinked;
}

inline const char* name(Mode mode) {
    switch (mode) {
        case Mode::LowEnergy:
            return contract::MODE_LOW_ENERGY;
        case Mode::Connected:
            return contract::MODE_CONNECTED;
        default:
            return contract::MODE_UNLINKED;
    }
}

/** The colours of the ring for `mode` at `ms` (milliseconds since the mode started). */
inline void pattern(Mode mode, unsigned long ms, Rgb* leds) {
    for (int i = 0; i < LEDS; i++) {
        if (mode == Mode::Unlinked) {
            leds[i] = (ms % BLINK_PERIOD_MS) < BLINK_ON_MS ? RED : OFF;
        } else if (mode == Mode::LowEnergy) {
            leds[i] = (i % 2 == 0) ? GREY : GOLD;
        } else {
            leds[i] = SOFT_WHITE;
        }
    }
}

/** The phrase to speak at power-on in `mode` (nullptr: none). */
inline const char* bootPhrase(Mode mode) {
    return mode == Mode::Unlinked ? contract::PHRASE_NOT_CONNECTED_LOG_IN : nullptr;
}

/** The phrase to speak when the mode changes from `from` to `to` (nullptr: none, also when nothing changes). */
inline const char* changePhrase(Mode from, Mode to) {
    if (from == to) return nullptr;
    if (to == Mode::Unlinked) return contract::PHRASE_NOT_CONNECTED_LOG_IN;
    if (to == Mode::LowEnergy) return contract::PHRASE_CONNECTED_LOW_ENERGY;
    return nullptr;  // connected: no phrase yet
}

}  // namespace head
