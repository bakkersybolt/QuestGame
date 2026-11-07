#include "live_stream.h"

#include <Arduino.h>
#include <math.h>

#include "messages.h"
#include "mqtt_link.h"
#include "audio.h"
#include "inputs.h"
#include "remote_log.h"
#include "sensors.h"
#include "wifi_link.h"

namespace live_stream {

namespace {
bool running = false;
bool paused = false;
unsigned long startedAt = 0;
unsigned long durationMs = 0;
unsigned long intervalMs = 200;
unsigned long lastSent = 0;
unsigned long sent = 0;
bool fullLogged = false, buildFailLogged = false;  // warn once, not 10 times per second

int clamp(int value, int low, int high) {
    return value < low ? low : (value > high ? high : value);
}

void publishMeasurements() {
    // NaN (a sensor without a value) is left out by buildLive
    contract::Measurement items[contract::LIVE_MAX_ITEMS] = {
        {"heap", static_cast<double>(ESP.getFreeHeap())},
        {"psram_free", static_cast<double>(ESP.getFreePsram())},
        {"rssi", static_cast<double>(wifi_link::rssi())},
        {"chip_temp_c", static_cast<double>(temperatureRead())},
    };
    constexpr size_t MAX = contract::LIVE_MAX_ITEMS;
    size_t count = 4;
    count += sensors::liveMeasurements(items + count, MAX - count);
    count += audio::measurements(items + count, MAX - count);
    if (count < MAX && inputs::keypadEnabled()) {
        items[count++] = {contract::MEASURE_KEYPAD_KEY, static_cast<double>(inputs::keypadKey())};
    }
    if (count < MAX) {
        items[count++] = {contract::MEASURE_BUTTON_PRESSED, inputs::buttonPressed() ? 1.0 : 0.0};
    } else if (!fullLogged) {
        fullLogged = true;
        LOG_WARN("Live: meer dan %u metingen, button_pressed valt weg (LIVE_MAX_ITEMS)", static_cast<unsigned>(MAX));
    }
    char payload[contract::LIVE_PAYLOAD_SIZE];
    if (!contract::buildLive(payload, sizeof(payload), millis(), items, count)) {
        if (!buildFailLogged) {
            buildFailLogged = true;
            LOG_WARN("Live: bericht past niet in %u bytes, niet verstuurd (LIVE_PAYLOAD_SIZE)",
                     static_cast<unsigned>(sizeof(payload)));
        }
        return;
    }
    if (mqtt_link::publish(contract::KIND_LIVE, payload, 0, false)) {
        sent++;
    }
}

void end(const char* why) {
    if (!running) {
        return;
    }
    running = false;
    paused = false;
    LOG_INFO("Live gestopt (%s), %lu metingen verstuurd", why, sent);
}
}  // namespace

void start(int seconds, int rateHz) {
    seconds = clamp(seconds, contract::LIVE_SECONDS_MIN, contract::LIVE_SECONDS_MAX);
    if (seconds == 0) {
        end("stopcommando");
        return;
    }
    rateHz = clamp(rateHz, contract::LIVE_RATE_HZ_MIN, contract::LIVE_RATE_HZ_MAX);
    durationMs = static_cast<unsigned long>(seconds) * 1000UL;
    intervalMs = 1000UL / static_cast<unsigned long>(rateHz);
    startedAt = millis();
    lastSent = startedAt - intervalMs;  // first measurement right away
    sent = 0;
    running = true;
    paused = false;
    LOG_INFO("Live gestart: %d s op %d Hz", seconds, rateHz);
}

void stop() {
    end("gestopt");
}

void pause() {
    paused = running;
}

void resume() {
    paused = false;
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
        end("tijd voorbij");
        return;
    }
    if (!mqtt_link::connected()) {
        end("geen verbinding met de broker");
        return;
    }
    if (paused || now - lastSent < intervalMs) {
        return;
    }
    // Keep the rhythm without catching up after a slow loop
    lastSent = (now - lastSent < 2 * intervalMs) ? lastSent + intervalMs : now;
    publishMeasurements();
}

}  // namespace live_stream
