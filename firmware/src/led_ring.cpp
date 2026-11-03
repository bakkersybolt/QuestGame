#include "led_ring.h"

#include <Adafruit_NeoPixel.h>
#include <Arduino.h>

#include "components.h"
#include "pins.h"
#include "remote_log.h"

namespace led_ring {

namespace {

constexpr uint8_t BRIGHTNESS = 51;  // 20 % of 255
constexpr int MAX_TEST_S = 10;
constexpr unsigned long STEP_MS = 80;

// Colour order GRB; if the colours come out wrong, the ring is GRBW (aansluitschema.md §7: check at first test)
Adafruit_NeoPixel ring(pins::LED_RING_COUNT, pins::LED_RING, NEO_GRB + NEO_KHZ800);
unsigned long testUntil = 0;
unsigned long lastStep = 0;
uint16_t step = 0;

void off() {
    ring.clear();
    ring.show();
}

}  // namespace

void begin() {
    ring.begin();
    ring.setBrightness(BRIGHTNESS);
    off();
    components::set(components::Id::LedRing, components::State::Unchecked, "test met test_led_ring");
}

void runTest(int seconds) {
    if (seconds < 1) seconds = 1;
    if (seconds > MAX_TEST_S) seconds = MAX_TEST_S;
    testUntil = millis() + static_cast<unsigned long>(seconds) * 1000UL;
    if (testUntil == 0) testUntil = 1;
    step = 0;
    lastStep = 0;
    LOG_INFO("Led-ring test %d s", seconds);
}

void maintain() {
    if (testUntil == 0) {
        return;
    }
    unsigned long now = millis();
    if (static_cast<long>(now - testUntil) >= 0) {
        testUntil = 0;
        off();
        return;
    }
    if (now - lastStep < STEP_MS) {
        return;
    }
    lastStep = now;
    // One bright led with a tail runs around; the colour shifts every round (red, green, blue, ...)
    ring.clear();
    uint16_t hue = static_cast<uint16_t>((step / pins::LED_RING_COUNT) * 21845u);
    for (int tail = 0; tail < 3; tail++) {
        int led = (step + pins::LED_RING_COUNT - tail) % pins::LED_RING_COUNT;
        uint8_t value = static_cast<uint8_t>(255 >> (tail * 2));
        ring.setPixelColor(led, ring.gamma32(ring.ColorHSV(hue, 255, value)));
    }
    ring.show();
    step++;
}

}  // namespace led_ring
