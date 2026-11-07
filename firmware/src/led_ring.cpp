#include "led_ring.h"

#include <Adafruit_NeoPixel.h>
#include <Arduino.h>

#include "components.h"
#include "pins.h"
#include "remote_log.h"

namespace led_ring {

namespace {

constexpr uint8_t BRIGHTNESS = 51;      // 20 % of 255
constexpr uint8_t GPS_BRIGHTNESS = 102;  // 40 %: visible outside in daylight, below the cap of ~50 %
constexpr int MAX_TEST_S = 10;
constexpr unsigned long STEP_MS = 80;

// Colour order GRB; if the colours come out wrong, the ring is GRBW (aansluitschema.md §7: check at first test)
Adafruit_NeoPixel ring(pins::LED_RING_COUNT, pins::LED_RING, NEO_GRB + NEO_KHZ800);
unsigned long testUntil = 0;
bool gpsTest = false;
unsigned long lastStep = 0;
uint16_t step = 0;

// Overlays over unlinked, compass and head: a signal, and the flash of a full log store
bool signalOn = false;
unsigned long signalStart = 0;
head::Rgb signalColor = head::OFF;
bool storageFull = false;
unsigned long fullSince = 0;
head::Rgb overlayShown[head::LEDS];
bool overlayPainted = false;  // overlayShown is on the ring

void off() {
    ring.clear();
    ring.show();
}

bool testsBusy() {
    return gpsTest || testUntil != 0;
}

/** The overlay frame at `now`; false when no overlay is on. */
bool overlay(unsigned long now, head::Rgb* leds) {
    if (signalOn) {
        if (head::signalPattern(signalColor, now - signalStart, leds)) {
            return true;
        }
        signalOn = false;
    }
    if (storageFull && head::storageFullFlash(now - fullSince)) {
        for (int i = 0; i < head::LEDS; i++) leds[i] = head::ORANGE;
        return true;
    }
    return false;
}

void paint(const head::Rgb* leds) {
    for (int i = 0; i < head::LEDS && i < pins::LED_RING_COUNT; i++) {
        ring.setPixelColor(i, ring.Color(leds[i].r, leds[i].g, leds[i].b));
    }
    ring.show();
}

void maintainOverlay(unsigned long now) {
    head::Rgb next[head::LEDS];
    if (testsBusy() || !overlay(now, next)) {
        overlayPainted = false;  // head or compass paints again (they waited while busy())
        return;
    }
    if (overlayPainted && memcmp(next, overlayShown, sizeof(next)) == 0) {
        return;
    }
    paint(next);
    memcpy(overlayShown, next, sizeof(overlayShown));
    overlayPainted = true;
}

void maintainTest(unsigned long now) {
    if (testUntil == 0) {
        return;
    }
    if (static_cast<long>(now - testUntil) >= 0) {
        testUntil = 0;
        off();  // a running satellite test paints again within half a second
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

void beginGpsTest() {
    gpsTest = true;
    ring.setBrightness(GPS_BRIGHTNESS);
}

void showGps(const gps_ring::Color* leds) {
    if (!gpsTest || testUntil != 0) {
        return;
    }
    ring.clear();
    for (int i = 0; i < gps_ring::LEDS && i < pins::LED_RING_COUNT; i++) {
        if (leds[i] == gps_ring::Color::Red) ring.setPixelColor(i, ring.Color(255, 0, 0));
        if (leds[i] == gps_ring::Color::Green) ring.setPixelColor(i, ring.Color(0, 255, 0));
    }
    ring.show();
}

void endGpsTest() {
    gpsTest = false;
    ring.setBrightness(BRIGHTNESS);
    if (testUntil == 0) {
        off();
    }
}

void startSignal(const head::Rgb& color) {
    signalColor = color;
    signalStart = millis();
    signalOn = true;
    overlayPainted = false;
}

void setStorageFull(bool full) {
    if (full && !storageFull) {
        fullSince = millis();
    }
    storageFull = full;
}

bool busy() {
    head::Rgb frame[head::LEDS];
    return testsBusy() || overlay(millis(), frame);
}

bool paintHead(const head::Rgb* leds) {
    if (busy()) {
        return false;
    }
    paint(leds);
    return true;
}

bool paintCompass(const compass_ring::Rgb* leds) {
    if (busy()) {
        return false;
    }
    for (int i = 0; i < compass_ring::LEDS && i < pins::LED_RING_COUNT; i++) {
        ring.setPixelColor(i, ring.Color(leds[i].r, leds[i].g, leds[i].b));
    }
    ring.show();
    return true;
}

void maintain() {
    unsigned long now = millis();
    maintainTest(now);
    maintainOverlay(now);
}

}  // namespace led_ring
