#pragma once

#include <stdint.h>

// The 1x4 keypad on one ADC pin through a resistor ladder (aansluitschema.md §5): free of Arduino code, so
// `pio test -e native` tests it (test/test_inputs/).
//   no key ~3300 mV · key 1 ~0 mV · key 2 ~600 mV · key 3 ~1050 mV · key 4 ~1650 mV
// The thresholds lie halfway between those levels. Final values after measuring (keypad_mv in the telemetry).
namespace keypad_ladder {

/** 0 = no key, 1-4 = the pressed key. */
int decode(int millivolts);

/** Takes a key only when it stays the same for `debounceMs`; one key at a time. */
class Debouncer {
public:
    explicit Debouncer(uint32_t debounceMs = 30) : debounceMs_(debounceMs) {}
    /** Feeds a raw reading; true when the stable key changed (read it with key()). */
    bool update(int rawKey, uint32_t nowMs);
    int key() const { return stable_; }

private:
    uint32_t debounceMs_;
    int stable_ = 0;
    int candidate_ = 0;
    uint32_t since_ = 0;
};

}  // namespace keypad_ladder
