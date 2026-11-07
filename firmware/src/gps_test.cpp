#include "gps_test.h"

#include <Arduino.h>

#include "components.h"
#include "gps_ring.h"
#include "led_ring.h"
#include "remote_log.h"
#include "sensors.h"

namespace gps_test {

namespace {

constexpr int MAX_MINUTES = 60;
constexpr unsigned long PAINT_MS = 500;

bool running = false;
unsigned long startedAt = 0;
unsigned long durationMs = 0;
unsigned long lastPaint = 0;
int minutesAsked = 0;
int maxSatellites = 0;
long firstFixMs = -1;
bool blinkOn = false;

}  // namespace

void start(int minutes) {
    if (minutes <= 0) {
        stop("stopcommando");
        return;
    }
    if (minutes > MAX_MINUTES) minutes = MAX_MINUTES;
    minutesAsked = minutes;
    durationMs = static_cast<unsigned long>(minutes) * 60000UL;
    startedAt = millis();
    lastPaint = 0;
    maxSatellites = 0;
    firstFixMs = -1;
    running = true;
    led_ring::beginGpsTest();
    LOGC_INFO(contract::COMPONENT_GPS, "Satelliettest gestart: %d min (duimknop stopt)", minutes);
}

void stop(const char* why) {
    if (!running) {
        return;
    }
    running = false;
    led_ring::endGpsTest();
    char result[64];
    gps_ring::formatResult(result, sizeof(result), maxSatellites,
                           firstFixMs < 0 ? -1 : static_cast<int32_t>(firstFixMs / 1000), minutesAsked);
    LOGC_INFO(contract::COMPONENT_GPS, "Satelliettest gestopt (%s): %s", why, result);
    if (sensors::gpsWorking()) {
        components::set(components::Id::Gps, components::State::Ok, result);
    }
}

bool active() {
    return running;
}

void maintain() {
    if (!running) {
        return;
    }
    unsigned long now = millis();
    if (now - startedAt >= durationMs) {
        stop("tijd voorbij");
        return;
    }
    int satellites = sensors::gpsSatellites();
    if (satellites > maxSatellites) maxSatellites = satellites;
    if (satellites > 0 && firstFixMs < 0) {
        firstFixMs = static_cast<long>(now - startedAt);
        LOGC_INFO(contract::COMPONENT_GPS, "Satelliettest: eerste satelliet na %ld s", firstFixMs / 1000);
    }
    if (now - lastPaint < PAINT_MS) {
        return;
    }
    lastPaint = now;
    blinkOn = !blinkOn;
    gps_ring::Color leds[gps_ring::LEDS];
    gps_ring::pattern(satellites, sensors::gpsWorking(), blinkOn, leds);
    led_ring::showGps(leds);
}

}  // namespace gps_test
