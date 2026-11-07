#include "head.h"

#include <Arduino.h>

#include "compass.h"
#include "config_store.h"
#include "led_ring.h"
#include "remote_log.h"

namespace head {

namespace {

constexpr unsigned long FRAME_MS = 20;

Mode current = Mode::Unlinked;
unsigned long modeSince = 0;
unsigned long lastFrame = 0;
Rgb shown[LEDS];
bool repaint = true;  // after a mode change, or after a test gave the ring back

}  // namespace

void begin() {
    char stored[16];
    bool found = config_store::loadMode(stored, sizeof(stored));
    current = found ? parse(stored) : Mode::Unlinked;
    modeSince = millis();
    repaint = true;
    LOGC_INFO(contract::COMPONENT_LED_RING, "Kop: %s%s", name(current), found ? "" : " (niets bewaard)");
    maintain();
}

void maintain() {
    unsigned long now = millis();
    if (!repaint && now - lastFrame < FRAME_MS) {
        return;
    }
    lastFrame = now;
    if (led_ring::busy() || compass::ownsRing()) {
        repaint = true;  // a test or the compass owns the ring; paint again once it is given back
        return;
    }
    Rgb next[LEDS];
    pattern(current, now - modeSince, next);
    bool same = !repaint;
    for (int i = 0; same && i < LEDS; i++) {
        same = next[i] == shown[i];
    }
    if (same) {
        return;
    }
    if (led_ring::paintHead(next)) {
        memcpy(shown, next, sizeof(shown));
        repaint = false;
    }
}

bool setMode(const char* value) {
    Mode next = parse(value);
    if (next == current) {
        return false;
    }
    current = next;
    modeSince = millis();
    repaint = true;
    if (!config_store::saveMode(name(next))) {
        LOGC_WARN(contract::COMPONENT_LED_RING, "Kop: mode %s niet bewaard in NVS", name(next));
    }
    return true;
}

Mode mode() {
    return current;
}

}  // namespace head
