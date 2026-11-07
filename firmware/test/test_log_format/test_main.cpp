// Native tests of the continuous log (lib/log_format): `pio test -e native`.
// The two sample chunks are copied verbatim from backend/tests/fixtures/log_chunks/afternoon.json (seq 0, indoors,
// and seq 13, outdoors), the only source for the shape of a log chunk (build plan sprint 6).
#include <ArduinoJson.h>
#include <math.h>
#include <string.h>
#include <unity.h>

#include "log_format.h"

using contract::LogChunk;
using contract::LogSignal;

void setUp() {}
void tearDown() {}

static const char* const FIXTURE_INDOOR =
    R"({"v": 1, "session_id": "3f9a1c2e", "seq": 0, "boot_epoch": 1794059996, "start_ms": 4000, "activity": "ssssssssssssssssssssssssswwwwwwwwwwssssssssssssssssssss--sss", "steps": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], "signals": [{"t": 0, "gps_sats": 0, "temp_c": 21.4, "humidity": 45.0, "wifi_rssi": -52, "battery_pct": 90}, {"t": 10, "gps_sats": 0, "temp_c": 21.4, "humidity": 45.0, "wifi_rssi": -52, "battery_pct": 90}, {"t": 20, "gps_sats": 0, "temp_c": 21.4, "humidity": 45.0, "wifi_rssi": -52, "battery_pct": 90}, {"t": 30, "gps_sats": 0, "temp_c": 21.4, "humidity": 45.0, "wifi_rssi": -52, "battery_pct": 90}, {"t": 40, "gps_sats": 0, "temp_c": 21.4, "humidity": 45.0, "wifi_rssi": -52, "battery_pct": 90}, {"t": 50, "gps_sats": 0, "temp_c": 21.4, "humidity": 45.0, "wifi_rssi": -52, "battery_pct": 90}]})";

static const char* const FIXTURE_OUTDOOR =
    R"({"v": 1, "session_id": "3f9a1c2e", "seq": 13, "boot_epoch": 1794059996, "start_ms": 784000, "activity": "wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwssssswwwwwwwwwwwwwwwwwwwwwwwww", "steps": [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 0, 0, 0, 0, 0, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2], "signals": [{"t": 0, "gps_sats": 8, "temp_c": 12.3, "humidity": 81.0, "wifi_rssi": null, "battery_pct": 88}, {"t": 10, "gps_sats": 8, "temp_c": 12.3, "humidity": 81.0, "wifi_rssi": null, "battery_pct": 88}, {"t": 20, "gps_sats": 8, "temp_c": 12.3, "humidity": 81.0, "wifi_rssi": null, "battery_pct": 88}, {"t": 30, "gps_sats": 8, "temp_c": 12.3, "humidity": 81.0, "wifi_rssi": null, "battery_pct": 88}, {"t": 40, "gps_sats": 8, "temp_c": 12.3, "humidity": 81.0, "wifi_rssi": null, "battery_pct": 88}, {"t": 50, "gps_sats": 8, "temp_c": 12.3, "humidity": 81.0, "wifi_rssi": null, "battery_pct": 88}]})";

/** Same JSON value: numbers within 1e-6 (45 == 45.0), same keys, same order in arrays. */
static bool sameJson(JsonVariantConst a, JsonVariantConst b) {
    if (a.isNull() || b.isNull()) return a.isNull() && b.isNull();
    if (a.is<const char*>() || b.is<const char*>()) {
        return a.is<const char*>() && b.is<const char*>() && strcmp(a.as<const char*>(), b.as<const char*>()) == 0;
    }
    if (a.is<JsonArrayConst>() || b.is<JsonArrayConst>()) {
        if (!a.is<JsonArrayConst>() || !b.is<JsonArrayConst>()) return false;
        JsonArrayConst x = a.as<JsonArrayConst>(), y = b.as<JsonArrayConst>();
        if (x.size() != y.size()) return false;
        for (size_t i = 0; i < x.size(); i++) {
            if (!sameJson(x[i], y[i])) return false;
        }
        return true;
    }
    if (a.is<JsonObjectConst>() || b.is<JsonObjectConst>()) {
        if (!a.is<JsonObjectConst>() || !b.is<JsonObjectConst>()) return false;
        JsonObjectConst x = a.as<JsonObjectConst>(), y = b.as<JsonObjectConst>();
        if (x.size() != y.size()) return false;
        for (JsonPairConst pair : x) {
            if (!sameJson(pair.value(), y[pair.key()])) return false;
        }
        return true;
    }
    return fabs(a.as<double>() - b.as<double>()) < 1e-6;
}

/** Feeds the fixture second by second through the ChunkBuilder, as log_store does on the device. */
static LogChunk buildFromFixture(JsonDocument& fixture) {
    log_format::ChunkBuilder builder;
    builder.start(fixture["session_id"], fixture["start_ms"].as<uint32_t>());
    const char* activity = fixture["activity"];
    JsonArray steps = fixture["steps"];
    JsonArray signals = fixture["signals"];
    size_t nextSignal = 0;
    for (size_t i = 0; i < strlen(activity); i++) {
        builder.addSecond(activity[i], steps[i].as<int>());
        if (builder.signalDue()) {
            TEST_ASSERT_TRUE(nextSignal < signals.size());
            JsonObject s = signals[nextSignal++];
            TEST_ASSERT_EQUAL(i, s["t"].as<int>());
            LogSignal signal = contract::emptyLogSignal(0);
            signal.gpsSats = s["gps_sats"].as<int8_t>();
            signal.tempC = s["temp_c"].as<float>();
            signal.humidity = s["humidity"].as<float>();
            signal.wifiRssi = s["wifi_rssi"].isNull() ? contract::LOG_WIFI_NOT_VISIBLE : s["wifi_rssi"].as<int16_t>();
            signal.batteryPct = s["battery_pct"].as<int8_t>();
            builder.addSignal(signal);
        }
    }
    TEST_ASSERT_EQUAL(signals.size(), nextSignal);
    TEST_ASSERT_TRUE(builder.full());
    LogChunk chunk = builder.chunk();
    chunk.seq = fixture["seq"].as<uint32_t>();
    return chunk;
}

static void assertSerializesLike(const char* fixtureJson) {
    JsonDocument fixture;
    TEST_ASSERT_FALSE(deserializeJson(fixture, fixtureJson));
    LogChunk chunk = buildFromFixture(fixture);

    char buf[contract::LOG_CHUNK_PAYLOAD_SIZE];
    size_t length = log_format::serialize(chunk, fixture["boot_epoch"].as<uint32_t>(), buf, sizeof(buf));
    TEST_ASSERT_GREATER_THAN(0, length);
    JsonDocument ours;
    TEST_ASSERT_FALSE(deserializeJson(ours, buf, length));
    TEST_ASSERT_TRUE_MESSAGE(sameJson(fixture.as<JsonVariantConst>(), ours.as<JsonVariantConst>()), buf);

    // Through a record on flash and back: the same message
    uint8_t record[log_format::RECORD_SIZE];
    TEST_ASSERT_TRUE(log_format::encode(chunk, record, sizeof(record)));
    LogChunk stored;
    TEST_ASSERT_TRUE(log_format::decode(record, sizeof(record), stored));
    char again[contract::LOG_CHUNK_PAYLOAD_SIZE];
    size_t againLength = log_format::serialize(stored, fixture["boot_epoch"].as<uint32_t>(), again, sizeof(again));
    TEST_ASSERT_EQUAL(length, againLength);
    TEST_ASSERT_EQUAL_STRING(buf, again);
}

static void test_indoor_minute_matches_the_fixture() {
    assertSerializesLike(FIXTURE_INDOOR);
}

static void test_outdoor_minute_matches_the_fixture() {
    assertSerializesLike(FIXTURE_OUTDOOR);  // wifi_rssi null: searched, home wifi not visible
}

static void test_signal_every_ten_seconds() {
    log_format::ChunkBuilder builder;
    TEST_ASSERT_FALSE(builder.signalDue());
    builder.addSecond('s', 0);  // not started: ignored
    TEST_ASSERT_EQUAL(0, builder.seconds());
    builder.start("0badcafe", 1234);
    int due = 0;
    for (int i = 0; i < 70; i++) {
        builder.addSecond('w', 2);
        if (builder.signalDue()) {
            due++;
            builder.addSignal(contract::emptyLogSignal(0));
        }
    }
    TEST_ASSERT_EQUAL(6, due);
    TEST_ASSERT_EQUAL(60, builder.seconds());  // full: the 10 extra seconds were ignored
    TEST_ASSERT_EQUAL(50, builder.chunk().signals[5].t);
    TEST_ASSERT_EQUAL_UINT32(1234, builder.chunk().startMs);
}

static void test_clamps_steps_and_unknown_codes() {
    log_format::ChunkBuilder builder;
    builder.start("0badcafe", 0);
    builder.addSecond('r', 40);  // a burst of the step counter
    builder.addSecond('x', -3);
    TEST_ASSERT_EQUAL(15, builder.chunk().steps[0]);
    TEST_ASSERT_EQUAL(0, builder.chunk().steps[1]);
    TEST_ASSERT_EQUAL_CHAR('-', builder.chunk().activity[1]);
}

static void test_short_chunk_without_time() {
    // The chunk the battery closes early, of a session that never saw a clock: boot_epoch null
    log_format::ChunkBuilder builder;
    builder.start("00c0ffee", 50000);
    for (int i = 0; i < 12; i++) {
        builder.addSecond('s', 0);
        if (builder.signalDue()) {
            LogSignal signal = contract::emptyLogSignal(0);
            signal.targetDistanceM = 42;
            builder.addSignal(signal);
        }
    }
    LogChunk chunk = builder.chunk();
    chunk.seq = 7;
    char buf[contract::LOG_CHUNK_PAYLOAD_SIZE];
    size_t length = log_format::serialize(chunk, 0, buf, sizeof(buf));
    TEST_ASSERT_GREATER_THAN(0, length);
    JsonDocument doc;
    TEST_ASSERT_FALSE(deserializeJson(doc, buf, length));
    TEST_ASSERT_TRUE(doc["boot_epoch"].isNull());
    TEST_ASSERT_EQUAL_STRING("ssssssssssss", doc["activity"]);
    TEST_ASSERT_EQUAL(2, doc["signals"].size());
    TEST_ASSERT_EQUAL(42, doc["signals"][1]["target_distance_m"].as<int>());
    TEST_ASSERT_FALSE(doc["signals"][1]["wifi_rssi"].is<int>());  // not measured: left out
    TEST_ASSERT_TRUE(doc["signals"][1]["gps_sats"].isNull());
}

static void test_damaged_record_is_refused() {
    log_format::ChunkBuilder builder;
    builder.start("0badcafe", 0);
    builder.addSecond('w', 2);
    builder.addSignal(contract::emptyLogSignal(0));
    uint8_t record[log_format::RECORD_SIZE];
    TEST_ASSERT_FALSE(log_format::encode(builder.chunk(), record, sizeof(record) - 1));
    TEST_ASSERT_TRUE(log_format::encode(builder.chunk(), record, sizeof(record)));
    LogChunk out;
    TEST_ASSERT_TRUE(log_format::decode(record, sizeof(record), out));
    TEST_ASSERT_TRUE(isnan(out.signals[0].tempC));
    TEST_ASSERT_EQUAL(contract::LOG_WIFI_NOT_MEASURED, out.signals[0].wifiRssi);
    record[100] ^= 0x01;  // a torn write
    TEST_ASSERT_FALSE(log_format::decode(record, sizeof(record), out));
    uint8_t empty[log_format::RECORD_SIZE] = {};
    TEST_ASSERT_FALSE(log_format::decode(empty, sizeof(empty), out));
    LogChunk invalid{};
    TEST_ASSERT_FALSE(log_format::encode(invalid, record, sizeof(record)));  // no session, no seconds
}

static void test_index_round_trip() {
    log_format::IndexEntry entries[2] = {{"0badcafe", 0, 61}, {"3f9a1c2e", 1794059996, 3}};
    uint8_t buf[log_format::INDEX_MAX_SIZE];
    size_t length = log_format::encodeIndex(entries, 2, buf, sizeof(buf));
    TEST_ASSERT_EQUAL(log_format::INDEX_HEADER_SIZE + 2 * log_format::INDEX_ENTRY_SIZE + 2, length);
    log_format::IndexEntry out[log_format::MAX_SESSIONS];
    size_t count = 99;
    TEST_ASSERT_TRUE(log_format::decodeIndex(buf, length, out, log_format::MAX_SESSIONS, count));
    TEST_ASSERT_EQUAL(2, count);
    TEST_ASSERT_EQUAL_STRING("3f9a1c2e", out[1].sessionId);
    TEST_ASSERT_EQUAL_UINT32(1794059996, out[1].bootEpoch);
    TEST_ASSERT_EQUAL_UINT32(61, out[0].acked);
    TEST_ASSERT_EQUAL(0, log_format::encodeIndex(entries, 2, buf, 20));  // too small
    buf[10] ^= 0xFF;
    TEST_ASSERT_FALSE(log_format::decodeIndex(buf, length, out, log_format::MAX_SESSIONS, count));
    TEST_ASSERT_EQUAL(0, count);
    // An empty index is valid
    length = log_format::encodeIndex(entries, 0, buf, sizeof(buf));
    TEST_ASSERT_TRUE(log_format::decodeIndex(buf, length, out, log_format::MAX_SESSIONS, count));
    TEST_ASSERT_EQUAL(0, count);
}

static void test_file_names() {
    char path[40];
    TEST_ASSERT_TRUE(log_format::filePath(path, sizeof(path), "3f9a1c2e", 2));
    TEST_ASSERT_EQUAL_STRING("/log/3f9a1c2e_2.bin", path);
    TEST_ASSERT_FALSE(log_format::filePath(path, 10, "3f9a1c2e", 2));
    char id[9];
    uint32_t fileNo = 0;
    TEST_ASSERT_TRUE(log_format::parseFileName("3f9a1c2e_12.bin", id, fileNo));
    TEST_ASSERT_EQUAL_STRING("3f9a1c2e", id);
    TEST_ASSERT_EQUAL_UINT32(12, fileNo);
    TEST_ASSERT_FALSE(log_format::parseFileName("index.bin", id, fileNo));
    TEST_ASSERT_FALSE(log_format::parseFileName("3F9A1C2E_1.bin", id, fileNo));
    TEST_ASSERT_FALSE(log_format::parseFileName("3f9a1c2e_.bin", id, fileNo));
    TEST_ASSERT_FALSE(log_format::parseFileName("3f9a1c2e_1.tmp", id, fileNo));
}

static void test_boot_epoch_and_session_id() {
    TEST_ASSERT_EQUAL_UINT32(1794059996, log_format::bootEpoch(1794060000, 4000));
    TEST_ASSERT_EQUAL_UINT32(1794059996, log_format::bootEpoch(1794060000, 4999));
    TEST_ASSERT_EQUAL_UINT32(0, log_format::bootEpoch(12, 4000));  // clock not set (1970)
    char id[9];
    log_format::sessionId(0x3f9a1c2e, id, sizeof(id));
    TEST_ASSERT_EQUAL_STRING("3f9a1c2e", id);
    log_format::sessionId(0x1, id, sizeof(id));
    TEST_ASSERT_EQUAL_STRING("00000001", id);
    TEST_ASSERT_TRUE(contract::isSessionId(id));
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_indoor_minute_matches_the_fixture);
    RUN_TEST(test_outdoor_minute_matches_the_fixture);
    RUN_TEST(test_signal_every_ten_seconds);
    RUN_TEST(test_clamps_steps_and_unknown_codes);
    RUN_TEST(test_short_chunk_without_time);
    RUN_TEST(test_damaged_record_is_refused);
    RUN_TEST(test_index_round_trip);
    RUN_TEST(test_file_names);
    RUN_TEST(test_boot_epoch_and_session_id);
    return UNITY_END();
}
