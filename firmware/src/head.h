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
// (compass.cpp: needle, calibration) takes the ring when it is on, except while unlinked blinks red. A `signal`
// (and the orange flash of a full log) goes over unlinked, compass and head (led_ring).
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

// One-off signals over the head (command `signal`, led_ring): pattern `contact` flashes SIGNAL_FLASHES times
// SIGNAL_ON_MS on, SIGNAL_OFF_MS off, in the colour of a guardian (frontend tokens: fire red, wind lavender, ice
// light blue, water deep blue).
constexpr Rgb FIRE = {255, 40, 0};
constexpr Rgb WIND = {170, 110, 255};
constexpr Rgb ICE = {120, 200, 255};
constexpr Rgb WATER = {0, 60, 255};
constexpr int SIGNAL_FLASHES = 4;
constexpr unsigned long SIGNAL_ON_MS = 200;
constexpr unsigned long SIGNAL_OFF_MS = 200;
constexpr unsigned long SIGNAL_DURATION_MS = SIGNAL_FLASHES * (SIGNAL_ON_MS + SIGNAL_OFF_MS);

// The log store is full (storage_full): a short orange flash over the whole ring every STORAGE_FULL_PERIOD_MS
constexpr Rgb ORANGE = {255, 110, 0};
constexpr unsigned long STORAGE_FULL_PERIOD_MS = 4000;
constexpr unsigned long STORAGE_FULL_ON_MS = 300;

/** The colour of a guardian (contract SIGNAL_COLOR_*); false for anything else. */
inline bool signalColor(const char* value, Rgb& out) {
    if (value == nullptr) return false;
    if (strcmp(value, contract::SIGNAL_COLOR_FIRE) == 0) out = FIRE;
    else if (strcmp(value, contract::SIGNAL_COLOR_WIND) == 0) out = WIND;
    else if (strcmp(value, contract::SIGNAL_COLOR_ICE) == 0) out = ICE;
    else if (strcmp(value, contract::SIGNAL_COLOR_WATER) == 0) out = WATER;
    else return false;
    return true;
}

/** The ring `ms` after a contact signal started; false once it is over (the ring goes back to what it was). */
inline bool signalPattern(Rgb color, unsigned long ms, Rgb* leds) {
    if (ms >= SIGNAL_DURATION_MS) return false;
    bool on = (ms % (SIGNAL_ON_MS + SIGNAL_OFF_MS)) < SIGNAL_ON_MS;
    for (int i = 0; i < LEDS; i++) leds[i] = on ? color : OFF;
    return true;
}

/** True while the storage-full flash is on at `ms` since the store became full. */
inline bool storageFullFlash(unsigned long ms) {
    return (ms % STORAGE_FULL_PERIOD_MS) < STORAGE_FULL_ON_MS;
}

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
