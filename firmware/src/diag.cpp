#include "diag.h"

#include <Arduino.h>
#include <string.h>

#include "audio.h"
#include "messages.h"
#include "mqtt_link.h"
#include "ota_link.h"
#include "remote_log.h"
#include "sensors.h"

namespace diag {

namespace {

constexpr unsigned long EVERY_MS = 1000;
constexpr size_t MAX_FIELDS = 32;
constexpr size_t MAX_LINES = 16;
// Fits the out buffer of esp-mqtt (2048, mqtt_link.cpp) with the topic
constexpr size_t PAYLOAD_SIZE = 1900;

struct Part {
    const char* id;
    bool running;
    unsigned long startedAt;
    unsigned long durationMs;
    unsigned long lastSent;
    unsigned long sent;
};

Part parts[] = {
    {contract::DIAG_COMPONENT_GPS, false, 0, 0, 0, 0},
    {contract::DIAG_COMPONENT_MICROPHONE, false, 0, 0, 0, 0},
};

char payload[PAYLOAD_SIZE];

Part* find(const char* id) {
    for (Part& part : parts) {
        if (strcmp(part.id, id) == 0) return &part;
    }
    return nullptr;
}

bool isGps(const Part& part) {
    return strcmp(part.id, contract::DIAG_COMPONENT_GPS) == 0;
}

void end(Part& part, const char* why) {
    if (!part.running) return;
    part.running = false;
    if (isGps(part)) sensors::setGpsRaw(false);
    LOGC_INFO(part.id, "Diagnose gestopt (%s), %lu berichten verstuurd", why, part.sent);
}

void publish(Part& part) {
    contract::DiagField fields[MAX_FIELDS];
    const char* lines[MAX_LINES];
    size_t lineCount = 0;
    size_t count = isGps(part) ? sensors::gpsDiag(fields, MAX_FIELDS, lines, lineCount, MAX_LINES)
                               : audio::micDiag(fields, MAX_FIELDS);
    // Too long (many NMEA sentences): drop sentences until it fits, the fields matter most
    size_t len = 0;
    for (;;) {
        len = contract::buildDiag(payload, sizeof(payload), part.id, millis(), fields, count, "nmea", lines,
                                  lineCount);
        if (len || lineCount == 0) break;
        lineCount /= 2;
    }
    if (len && mqtt_link::publish(contract::KIND_DIAG, payload, 0, false)) {
        part.sent++;
    }
}

}  // namespace

void start(const char* component, int seconds) {
    Part* part = find(component);
    if (!part) return;  // parseCommand only lets known parts through
    if (seconds <= 0) {
        end(*part, "stopcommando");
        return;
    }
    if (seconds > contract::DIAG_SECONDS_MAX) seconds = contract::DIAG_SECONDS_MAX;
    part->durationMs = static_cast<unsigned long>(seconds) * 1000UL;
    part->startedAt = millis();
    part->lastSent = part->startedAt - EVERY_MS;  // first message right away
    part->sent = 0;
    part->running = true;
    if (isGps(*part)) sensors::setGpsRaw(true);
    LOGC_INFO(part->id, "Diagnose gestart: %d s", seconds);
}

void maintain() {
    unsigned long now = millis();
    for (Part& part : parts) {
        if (!part.running) continue;
        if (now - part.startedAt >= part.durationMs) {
            end(part, "tijd voorbij");
            continue;
        }
        if (!mqtt_link::connected() || ota_link::updating() || now - part.lastSent < EVERY_MS) continue;
        part.lastSent = now;
        publish(part);
    }
}

}  // namespace diag
