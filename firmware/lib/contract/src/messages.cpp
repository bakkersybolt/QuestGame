#include "messages.h"

#include <ArduinoJson.h>
#include <math.h>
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

bool isSignalColor(const char* value) {
    return strcmp(value, SIGNAL_COLOR_FIRE) == 0 || strcmp(value, SIGNAL_COLOR_WIND) == 0 ||
           strcmp(value, SIGNAL_COLOR_ICE) == 0 || strcmp(value, SIGNAL_COLOR_WATER) == 0;
}

LogSignal emptyLogSignal(uint8_t t) {
    LogSignal signal;
    signal.t = t;
    signal.gpsSats = -1;
    signal.tempC = NAN;
    signal.humidity = NAN;
    signal.wifiRssi = LOG_WIFI_NOT_MEASURED;
    signal.batteryPct = -1;
    signal.targetDistanceM = -1;
    return signal;
}

bool isSessionId(const char* value) {
    if (value == nullptr || strlen(value) != static_cast<size_t>(LOG_SESSION_ID_LENGTH)) {
        return false;
    }
    for (int i = 0; i < LOG_SESSION_ID_LENGTH; i++) {
        char c = value[i];
        if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) {
            return false;
        }
    }
    return true;
}

namespace {

bool isActivityCode(char c) {
    return c != '\0' && strchr(ACTIVITY_CODES, c) != nullptr;
}

bool inRange(double value, int low, int high) {
    return value == value && value >= low && value <= high;  // NaN fails the first test
}

/** One decimal, as the contract says for temp_c and humidity. */
double oneDecimal(float value) {
    return roundf(value * 10.0f) / 10.0;
}

}  // namespace

size_t buildLogChunk(char* buf, size_t size, const LogChunk& chunk) {
    if (!isSessionId(chunk.sessionId) || chunk.seconds < 1 || chunk.seconds > LOG_CHUNK_MAX_SECONDS ||
        chunk.seq > static_cast<uint32_t>(LOG_SEQ_MAX) || chunk.signalCount > LOG_CHUNK_MAX_SIGNALS) {
        return 0;
    }
    if (chunk.bootEpoch != 0 && (chunk.bootEpoch < static_cast<uint32_t>(LOG_BOOT_EPOCH_MIN) ||
                                 chunk.bootEpoch > static_cast<uint32_t>(LOG_BOOT_EPOCH_MAX))) {
        return 0;
    }
    char activity[LOG_CHUNK_MAX_SECONDS + 1];
    for (uint8_t i = 0; i < chunk.seconds; i++) {
        if (!isActivityCode(chunk.activity[i]) || chunk.steps[i] > LOG_STEPS_MAX) {
            return 0;
        }
        activity[i] = chunk.activity[i];
    }
    activity[chunk.seconds] = '\0';
    for (uint8_t i = 0; i < chunk.signalCount; i++) {
        if (chunk.signals[i].t >= chunk.seconds || (i > 0 && chunk.signals[i].t <= chunk.signals[i - 1].t)) {
            return 0;
        }
    }

    JsonDocument doc;
    doc["v"] = VERSION;
    doc["session_id"] = chunk.sessionId;
    doc["seq"] = chunk.seq;
    if (chunk.bootEpoch == 0) {
        doc["boot_epoch"] = nullptr;
    } else {
        doc["boot_epoch"] = chunk.bootEpoch;
    }
    doc["start_ms"] = chunk.startMs;
    doc["activity"] = activity;
    JsonArray steps = doc["steps"].to<JsonArray>();
    for (uint8_t i = 0; i < chunk.seconds; i++) {
        steps.add(chunk.steps[i]);
    }
    JsonArray signals = doc["signals"].to<JsonArray>();
    for (uint8_t i = 0; i < chunk.signalCount; i++) {
        const LogSignal& s = chunk.signals[i];
        JsonObject item = signals.add<JsonObject>();
        item["t"] = s.t;
        if (inRange(s.gpsSats, LOG_GPS_SATS_MIN, LOG_GPS_SATS_MAX)) item["gps_sats"] = s.gpsSats;
        if (inRange(s.tempC, LOG_TEMP_C_MIN, LOG_TEMP_C_MAX)) item["temp_c"] = oneDecimal(s.tempC);
        if (inRange(s.humidity, LOG_HUMIDITY_MIN, LOG_HUMIDITY_MAX)) item["humidity"] = oneDecimal(s.humidity);
        if (s.wifiRssi == LOG_WIFI_NOT_VISIBLE) {
            item["wifi_rssi"] = nullptr;
        } else if (inRange(s.wifiRssi, LOG_WIFI_RSSI_MIN, LOG_WIFI_RSSI_MAX)) {
            item["wifi_rssi"] = s.wifiRssi;
        }
        if (inRange(s.batteryPct, LOG_BATTERY_PCT_MIN, LOG_BATTERY_PCT_MAX)) item["battery_pct"] = s.batteryPct;
        if (inRange(s.targetDistanceM, LOG_TARGET_DISTANCE_M_MIN, LOG_TARGET_DISTANCE_M_MAX)) {
            item["target_distance_m"] = s.targetDistanceM;
        }
    }
    return finish(doc, buf, size);
}

ParseResult parseLogChunkAck(const char* json, size_t len, LogChunkAck& out) {
    memset(&out, 0, sizeof(out));
    JsonDocument doc;
    if (deserializeJson(doc, json, len)) {
        return ParseResult::InvalidJson;
    }
    if ((doc["v"] | 0) != VERSION) {
        return ParseResult::UnsupportedVersion;
    }
    const char* sessionId = doc["session_id"] | "";
    JsonVariant seq = doc["seq"];
    if (!isSessionId(sessionId) || !seq.is<uint32_t>() || seq.as<uint32_t>() > static_cast<uint32_t>(LOG_SEQ_MAX)) {
        return ParseResult::InvalidArgs;
    }
    copyString(out.sessionId, sizeof(out.sessionId), sessionId);
    out.seq = seq.as<uint32_t>();
    return ParseResult::Ok;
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
    if (strcmp(out.name, CMD_SIGNAL) == 0) {
        const char* pattern = args["pattern"] | "";
        const char* color = args["color"] | "";
        if (strcmp(pattern, SIGNAL_PATTERN_CONTACT) != 0 || !isSignalColor(color)) {
            return ParseResult::InvalidArgs;
        }
        copyString(out.signalPattern, sizeof(out.signalPattern), pattern);
        copyString(out.signalColor, sizeof(out.signalColor), color);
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
