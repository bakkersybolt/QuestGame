#include "messages.h"

#include <ArduinoJson.h>
#include <stdio.h>
#include <string.h>

namespace contract {

namespace {

size_t finish(JsonDocument& doc, char* buf, size_t size) {
    if (doc.overflowed()) {
        return 0;
    }
    size_t needed = measureJson(doc);
    if (needed + 1 > size) {
        return 0;
    }
    return serializeJson(doc, buf, size);
}

void copyString(char* dst, size_t size, const char* src) {
    if (size == 0) {
        return;
    }
    strncpy(dst, src ? src : "", size - 1);
    dst[size - 1] = '\0';
}

}  // namespace

bool buildTopic(char* buf, size_t size, const char* deviceId, const char* kind) {
    int n = snprintf(buf, size, "%s/%s/%s", TOPIC_PREFIX, deviceId, kind);
    return n > 0 && static_cast<size_t>(n) < size;
}

static size_t buildMeasurements(char* buf, size_t size, uint32_t uptimeMs, const Measurement* items, size_t count,
                                const Flag* flags = nullptr, size_t flagCount = 0) {
    JsonDocument doc;
    doc["v"] = VERSION;
    doc["uptime_ms"] = uptimeMs;
    JsonObject data = doc["data"].to<JsonObject>();
    for (size_t i = 0; i < count; i++) {
        if (items[i].value != items[i].value) {
            continue;  // NaN: a sensor without a value; JSON has no NaN
        }
        data[items[i].key] = items[i].value;
    }
    for (size_t i = 0; i < flagCount; i++) {
        data[flags[i].key] = flags[i].value;
    }
    return finish(doc, buf, size);
}

size_t buildTelemetryWithFlags(char* buf, size_t size, uint32_t uptimeMs, const Measurement* items, size_t count,
                               const Flag* flags, size_t flagCount) {
    return buildMeasurements(buf, size, uptimeMs, items, count, flags, flagCount);
}

size_t buildComponents(char* buf, size_t size, const ComponentStatus* items, size_t count) {
    JsonDocument doc;
    doc["v"] = VERSION;
    JsonObject components = doc["components"].to<JsonObject>();
    for (size_t i = 0; i < count; i++) {
        JsonObject item = components[items[i].id].to<JsonObject>();
        item["state"] = items[i].state;
        if (items[i].detail && items[i].detail[0]) {
            item["detail"] = items[i].detail;
        }
    }
    return finish(doc, buf, size);
}

size_t buildTelemetry(char* buf, size_t size, uint32_t uptimeMs, const Measurement* items, size_t count) {
    return buildMeasurements(buf, size, uptimeMs, items, count);
}

size_t buildLive(char* buf, size_t size, uint32_t uptimeMs, const Measurement* items, size_t count) {
    return buildMeasurements(buf, size, uptimeMs, items, count);
}

size_t buildStatus(char* buf, size_t size, const char* state) {
    JsonDocument doc;
    doc["v"] = VERSION;
    doc["state"] = state;
    return finish(doc, buf, size);
}

size_t buildInfo(char* buf, size_t size, const char* firmware, const char* board, const char* ip,
                 const char* resetReason) {
    JsonDocument doc;
    doc["v"] = VERSION;
    doc["firmware"] = firmware;
    doc["board"] = board;
    if (ip && ip[0]) {
        doc["ip"] = ip;
    }
    if (resetReason && resetReason[0]) {
        doc["reset_reason"] = resetReason;
    }
    return finish(doc, buf, size);
}

size_t buildLog(char* buf, size_t size, LogLevel level, const char* msg, const char* component) {
    JsonDocument doc;
    doc["v"] = VERSION;
    doc["level"] = LOG_LEVEL_NAMES[static_cast<int>(level)];
    doc["msg"] = msg;
    if (component && component[0]) {
        doc["component"] = component;
    }
    return finish(doc, buf, size);
}

size_t buildDiag(char* buf, size_t size, const char* component, uint32_t uptimeMs, const DiagField* fields,
                 size_t count, const char* listKey, const char* const* lines, size_t lineCount) {
    JsonDocument doc;
    doc["v"] = VERSION;
    doc["component"] = component;
    doc["uptime_ms"] = uptimeMs;
    JsonObject data = doc["data"].to<JsonObject>();
    for (size_t i = 0; i < count; i++) {
        if (fields[i].text) {
            data[fields[i].key] = fields[i].text;
        } else if (fields[i].number == fields[i].number) {  // NaN: no value, JSON has no NaN
            data[fields[i].key] = fields[i].number;
        }
    }
    if (listKey && lines && lineCount) {
        JsonArray list = data[listKey].to<JsonArray>();
        for (size_t i = 0; i < lineCount; i++) {
            list.add(lines[i]);
        }
    }
    return finish(doc, buf, size);
}

bool isMode(const char* value) {
    return strcmp(value, MODE_UNLINKED) == 0 || strcmp(value, MODE_LOW_ENERGY) == 0 ||
           strcmp(value, MODE_CONNECTED) == 0;
}

bool isPhrase(const char* key) {
    return strcmp(key, PHRASE_NOT_CONNECTED_LOG_IN) == 0 || strcmp(key, PHRASE_CONNECTED_LOW_ENERGY) == 0;
}

ParseResult parseMode(const char* json, size_t len, char* out, size_t size) {
    copyString(out, size, "");
    JsonDocument doc;
    if (deserializeJson(doc, json, len)) {
        return ParseResult::InvalidJson;
    }
    if ((doc["v"] | 0) != VERSION) {
        return ParseResult::UnsupportedVersion;
    }
    const char* mode = doc["mode"] | "";
    if (!isMode(mode)) {
        return ParseResult::InvalidArgs;
    }
    copyString(out, size, mode);
    return ParseResult::Ok;
}

bool isCompassMode(const char* value) {
    return strcmp(value, COMPASS_MODE_OFF) == 0 || strcmp(value, COMPASS_MODE_NORTH) == 0 ||
           strcmp(value, COMPASS_MODE_TARGET) == 0;
}

ParseResult parseCompass(const char* json, size_t len, CompassMessage& out) {
    memset(&out, 0, sizeof(out));
    JsonDocument doc;
    if (deserializeJson(doc, json, len)) {
        return ParseResult::InvalidJson;
    }
    if ((doc["v"] | 0) != VERSION) {
        return ParseResult::UnsupportedVersion;
    }
    const char* mode = doc["mode"] | "";
    if (!isCompassMode(mode)) {
        return ParseResult::InvalidArgs;
    }
    if (strcmp(mode, COMPASS_MODE_TARGET) == 0) {
        JsonVariant lat = doc["lat_e6"];
        JsonVariant lon = doc["lon_e6"];
        JsonVariant radius = doc["radius_m"];
        if (!lat.is<int32_t>() || !lon.is<int32_t>() || !radius.is<int>()) {
            return ParseResult::InvalidArgs;
        }
        int32_t latE6 = lat.as<int32_t>();
        int32_t lonE6 = lon.as<int32_t>();
        int radiusM = radius.as<int>();
        if (latE6 < -90000000 || latE6 > 90000000 || lonE6 < -180000000 || lonE6 > 180000000 ||
            radiusM < COMPASS_RADIUS_M_MIN || radiusM > COMPASS_RADIUS_M_MAX) {
            return ParseResult::InvalidArgs;
        }
        out.latE6 = latE6;
        out.lonE6 = lonE6;
        out.radiusM = radiusM;
    }
    copyString(out.mode, sizeof(out.mode), mode);
    return ParseResult::Ok;
}

size_t buildCompass(char* buf, size_t size, const CompassMessage& message) {
    JsonDocument doc;
    doc["v"] = VERSION;
    doc["mode"] = message.mode;
    if (strcmp(message.mode, COMPASS_MODE_TARGET) == 0) {
        doc["lat_e6"] = message.latE6;
        doc["lon_e6"] = message.lonE6;
        doc["radius_m"] = message.radiusM;
    }
    return finish(doc, buf, size);
}

bool isDiagComponent(const char* id) {
    return strcmp(id, DIAG_COMPONENT_GPS) == 0 || strcmp(id, DIAG_COMPONENT_MICROPHONE) == 0;
}

size_t buildAck(char* buf, size_t size, const char* commandId, bool ok, const char* error) {
    JsonDocument doc;
    doc["v"] = VERSION;
    doc["id"] = commandId;
    doc["ok"] = ok;
    if (!ok && error) {
        doc["error"] = error;
    }
    return finish(doc, buf, size);
}

ParseResult parseCommand(const char* json, size_t len, Command& out) {
    memset(&out, 0, sizeof(out));
    JsonDocument doc;
    if (deserializeJson(doc, json, len)) {
        return ParseResult::InvalidJson;
    }
    copyString(out.id, sizeof(out.id), doc["id"] | "");
    copyString(out.name, sizeof(out.name), doc["name"] | "");

    if ((doc["v"] | 0) != VERSION) {
        return ParseResult::UnsupportedVersion;
    }
    if (out.id[0] == '\0') {
        return ParseResult::InvalidJson;
    }

    JsonVariant args = doc["args"];
    if (strcmp(out.name, CMD_BLINK) == 0) {
        int times = args["times"] | BLINK_TIMES_DEFAULT;
        if (times < BLINK_TIMES_MIN || times > BLINK_TIMES_MAX) {
            return ParseResult::InvalidArgs;
        }
        out.blinkTimes = times;
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_PING) == 0) {
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_LIVE) == 0) {
        int seconds = args["seconds"] | LIVE_SECONDS_DEFAULT;
        int rateHz = args["rate_hz"] | LIVE_RATE_HZ_DEFAULT;
        if (seconds < LIVE_SECONDS_MIN || seconds > LIVE_SECONDS_MAX || rateHz < LIVE_RATE_HZ_MIN ||
            rateHz > LIVE_RATE_HZ_MAX) {
            return ParseResult::InvalidArgs;
        }
        out.liveSeconds = seconds;
        out.liveRateHz = rateHz;
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_TEST_LED_RING) == 0 || strcmp(out.name, CMD_TEST_SPEAKER) == 0) {
        bool ring = strcmp(out.name, CMD_TEST_LED_RING) == 0;
        int low = ring ? TEST_LED_RING_SECONDS_MIN : TEST_SPEAKER_SECONDS_MIN;
        int high = ring ? TEST_LED_RING_SECONDS_MAX : TEST_SPEAKER_SECONDS_MAX;
        int seconds = args["seconds"] | (ring ? TEST_LED_RING_SECONDS_DEFAULT : TEST_SPEAKER_SECONDS_DEFAULT);
        if (seconds < low || seconds > high) {
            return ParseResult::InvalidArgs;
        }
        out.testSeconds = seconds;
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_TEST_GPS) == 0) {
        int minutes = args["minutes"] | TEST_GPS_MINUTES_DEFAULT;
        if (minutes < TEST_GPS_MINUTES_MIN || minutes > TEST_GPS_MINUTES_MAX) {
            return ParseResult::InvalidArgs;
        }
        out.testMinutes = minutes;
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_DIAG) == 0) {
        const char* component = args["component"] | "";
        int seconds = args["seconds"] | DIAG_SECONDS_DEFAULT;
        if (!isDiagComponent(component) || seconds < DIAG_SECONDS_MIN || seconds > DIAG_SECONDS_MAX) {
            return ParseResult::InvalidArgs;
        }
        copyString(out.diagComponent, sizeof(out.diagComponent), component);
        out.diagSeconds = seconds;
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_PLAY_PHRASE) == 0) {
        const char* phrase = args["phrase"] | "";
        if (!isPhrase(phrase)) {
            return ParseResult::InvalidArgs;
        }
        copyString(out.phrase, sizeof(out.phrase), phrase);
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_CALIBRATE_COMPASS) == 0) {
        int seconds = args["seconds"] | CALIBRATE_COMPASS_SECONDS_DEFAULT;
        if (seconds < CALIBRATE_COMPASS_SECONDS_MIN || seconds > CALIBRATE_COMPASS_SECONDS_MAX) {
            return ParseResult::InvalidArgs;
        }
        out.calibrateSeconds = seconds;
        return ParseResult::Ok;
    }
    if (strcmp(out.name, CMD_ALIGN_RING) == 0) {
        const char* step = args["step"] | "";
        if (strcmp(step, ALIGN_RING_STEP_START) != 0 && strcmp(step, ALIGN_RING_STEP_CONFIRM) != 0 &&
            strcmp(step, ALIGN_RING_STEP_CANCEL) != 0) {
            return ParseResult::InvalidArgs;
        }
        copyString(out.alignStep, sizeof(out.alignStep), step);
        return ParseResult::Ok;
    }
    return ParseResult::UnknownCommand;
}

const char* errorCode(ParseResult result) {
    switch (result) {
        case ParseResult::Ok:
            return nullptr;
        case ParseResult::UnsupportedVersion:
            return ERROR_UNSUPPORTED_VERSION;
        case ParseResult::UnknownCommand:
            return ERROR_UNKNOWN_COMMAND;
        case ParseResult::InvalidJson:
        case ParseResult::InvalidArgs:
            return ERROR_INVALID_ARGS;
    }
    return ERROR_INVALID_ARGS;
}

}  // namespace contract
