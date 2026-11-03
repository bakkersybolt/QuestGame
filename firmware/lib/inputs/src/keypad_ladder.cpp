#include "keypad_ladder.h"

namespace keypad_ladder {

int decode(int millivolts) {
    if (millivolts < 300) return 1;    // ~0 mV
    if (millivolts < 825) return 2;    // ~600 mV
    if (millivolts < 1350) return 3;   // ~1050 mV
    if (millivolts < 2475) return 4;   // ~1650 mV
    return 0;                          // ~3300 mV: no key
}

bool Debouncer::update(int rawKey, uint32_t nowMs) {
    if (rawKey != candidate_) {
        candidate_ = rawKey;
        since_ = nowMs;
        return false;
    }
    if (candidate_ != stable_ && nowMs - since_ >= debounceMs_) {
        stable_ = candidate_;
        return true;
    }
    return false;
}

}  // namespace keypad_ladder
