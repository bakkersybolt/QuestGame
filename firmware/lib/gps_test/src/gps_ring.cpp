#include "gps_ring.h"

#include <stdio.h>

namespace gps_ring {

void pattern(int satellites, bool gpsWorking, bool blinkOn, Color out[LEDS]) {
    for (int i = 0; i < LEDS; i++) {
        out[i] = Color::Off;
    }
    if (!gpsWorking) {
        out[0] = blinkOn ? Color::Red : Color::Off;
        return;
    }
    out[0] = Color::Red;
    int shown = satellites < 0 ? 0 : (satellites > MAX_SHOWN ? MAX_SHOWN : satellites);
    for (int i = 1; i <= shown; i++) {
        out[i] = Color::Green;
    }
}

void formatResult(char* buf, size_t size, int maxSatellites, int32_t firstFixSeconds, int minutes) {
    if (firstFixSeconds < 0) {
        snprintf(buf, size, "test: geen satellieten in %d min", minutes);
        return;
    }
    snprintf(buf, size, "test: max %d satellieten, eerste na %d:%02d", maxSatellites,
             static_cast<int>(firstFixSeconds / 60), static_cast<int>(firstFixSeconds % 60));
}

}  // namespace gps_ring
