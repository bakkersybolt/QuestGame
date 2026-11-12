// Native tests of the contract code: `pio test -e native` (runs on the laptop, no ESP32 needed).
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <unity.h>

#include "device_config.h"
#include "messages.h"

using namespace contract;

void setUp() {}
void tearDown() {}

static void test_topic() {
    char buf[64];
    TEST_ASSERT_TRUE(buildTopic(buf, sizeof(buf), "keuken-1", KIND_TELEMETRY));
    TEST_ASSERT_EQUAL_STRING("devices/keuken-1/telemetry", buf);
    TEST_ASSERT_FALSE(buildTopic(buf, 10, "keuken-1", KIND_TELEMETRY));
}

static void test_telemetry() {
    char buf[128];
    Measurement items[] = {{"heap", 182340}, {"rssi", -61}};
    TEST_ASSERT_GREATER_THAN(0, buildTelemetry(buf, sizeof(buf), 5000, items, 2));
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"uptime_ms\":5000,\"data\":{\"heap\":182340,\"rssi\":-61}}", buf);
    TEST_ASSERT_EQUAL(0, buildTelemetry(buf, 10, 5000, items, 2));
}

static void test_full_live_message_fits_the_buffer() {
    // Every key the firmware may send live (live_stream.cpp, sensors, compass, audio, inputs), with long values
    const char* keys[] = {"heap", "psram_free", "rssi", "chip_temp_c", MEASURE_ACCEL_G, MEASURE_HEADING_DEG,
                          MEASURE_MAG_X_UT, MEASURE_MAG_Y_UT, MEASURE_MAG_Z_UT, MEASURE_ACC_X, MEASURE_ACC_Y,
                          MEASURE_ACC_Z, MEASURE_TILT_DEG, MEASURE_TARGET_DISTANCE_M, MEASURE_TARGET_BEARING_DEG,
                          MEASURE_MIC_DB, MEASURE_KEYPAD_KEY, MEASURE_BUTTON_PRESSED};
    constexpr size_t COUNT = sizeof(keys) / sizeof(keys[0]);
    TEST_ASSERT_LESS_OR_EQUAL(LIVE_MAX_ITEMS, COUNT);
    Measurement items[COUNT];
    for (size_t i = 0; i < COUNT; i++) items[i] = {keys[i], -12345.6789012345};
    char buf[LIVE_PAYLOAD_SIZE];
    TEST_ASSERT_GREATER_THAN(0, buildLive(buf, sizeof(buf), 4294967295u, items, COUNT));
}

static void test_live() {
    char buf[160];
    Measurement items[] = {{"heap", 250000}, {"psram_free", 8000000}, {"rssi", -60}, {"chip_temp_c", 41.5}};
    TEST_ASSERT_GREATER_THAN(0, buildLive(buf, sizeof(buf), 1200, items, 4));
    TEST_ASSERT_EQUAL_STRING(
        "{\"v\":1,\"uptime_ms\":1200,\"data\":{\"heap\":250000,\"psram_free\":8000000,\"rssi\":-60,"
        "\"chip_temp_c\":41.5}}",
        buf);
    TEST_ASSERT_EQUAL(0, buildLive(buf, 10, 1200, items, 4));
}

static void test_info_optional_fields() {
    char buf[160];
    buildInfo(buf, sizeof(buf), "0.1.0", "firebeetle2-esp32s3", "192.168.1.42", RESET_OTA_ROLLBACK);
    TEST_ASSERT_EQUAL_STRING(
        "{\"v\":1,\"firmware\":\"0.1.0\",\"board\":\"firebeetle2-esp32s3\",\"ip\":\"192.168.1.42\","
        "\"reset_reason\":\"ota_rollback\"}",
        buf);
    buildInfo(buf, sizeof(buf), "0.1.0", "firebeetle2-esp32s3", "", nullptr);
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"firmware\":\"0.1.0\",\"board\":\"firebeetle2-esp32s3\"}", buf);
}

static void test_status_info_log_ack() {
    char buf[128];
    buildStatus(buf, sizeof(buf), STATE_ONLINE);
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"state\":\"online\"}", buf);
    buildInfo(buf, sizeof(buf), "0.1.0", "esp32dev");
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"firmware\":\"0.1.0\",\"board\":\"esp32dev\"}", buf);
    buildLog(buf, sizeof(buf), LogLevel::Warn, "wifi zwak");
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"level\":\"warn\",\"msg\":\"wifi zwak\"}", buf);
    buildAck(buf, sizeof(buf), "c1", true, nullptr);
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"id\":\"c1\",\"ok\":true}", buf);
    buildAck(buf, sizeof(buf), "c2", false, ERROR_UNKNOWN_COMMAND);
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"id\":\"c2\",\"ok\":false,\"error\":\"unknown_command\"}", buf);
}

static ParseResult parse(const char* json, Command& cmd) {
    return parseCommand(json, strlen(json), cmd);
}

static void test_parse_blink() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"a\",\"name\":\"blink\",\"args\":{\"times\":5}}", cmd));
    TEST_ASSERT_EQUAL_STRING("a", cmd.id);
    TEST_ASSERT_EQUAL(5, cmd.blinkTimes);
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"b\",\"name\":\"blink\",\"args\":{}}", cmd));
    TEST_ASSERT_EQUAL(BLINK_TIMES_DEFAULT, cmd.blinkTimes);
}

static void test_parse_ping() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"p\",\"name\":\"ping\",\"args\":{}}", cmd));
    TEST_ASSERT_EQUAL_STRING("ping", cmd.name);
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"p\",\"name\":\"ping\"}", cmd));
}

static void test_parse_live() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::Ok,
                      parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{\"seconds\":30,\"rate_hz\":10}}", cmd));
    TEST_ASSERT_EQUAL(30, cmd.liveSeconds);
    TEST_ASSERT_EQUAL(10, cmd.liveRateHz);
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{}}", cmd));
    TEST_ASSERT_EQUAL(LIVE_SECONDS_DEFAULT, cmd.liveSeconds);
    TEST_ASSERT_EQUAL(LIVE_RATE_HZ_DEFAULT, cmd.liveRateHz);
    // seconds 0 stops a running stream
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{\"seconds\":0}}", cmd));
    TEST_ASSERT_EQUAL(0, cmd.liveSeconds);
    // limits
    TEST_ASSERT_EQUAL(ParseResult::Ok,
                      parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{\"seconds\":300,\"rate_hz\":1}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{\"seconds\":301}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{\"seconds\":-1}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{\"rate_hz\":0}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"l\",\"name\":\"live\",\"args\":{\"rate_hz\":11}}", cmd));
    TEST_ASSERT_EQUAL_STRING("l", cmd.id);  // still filled for the ack
}

static void test_components() {
    char buf[256];
    ComponentStatus items[] = {
        {COMPONENT_IMU, COMP_STATE_OK, nullptr},
        {COMPONENT_CAMERA, COMP_STATE_MISSING, "geen antwoord op 0x30"},
        {COMPONENT_SPEAKER, COMP_STATE_UNCHECKED, ""},
    };
    TEST_ASSERT_GREATER_THAN(0, buildComponents(buf, sizeof(buf), items, 3));
    TEST_ASSERT_EQUAL_STRING(
        "{\"v\":1,\"components\":{\"imu\":{\"state\":\"ok\"},"
        "\"camera\":{\"state\":\"missing\",\"detail\":\"geen antwoord op 0x30\"},"
        "\"speaker\":{\"state\":\"unchecked\"}}}",
        buf);
    TEST_ASSERT_EQUAL(0, buildComponents(buf, 20, items, 3));
}

static void test_telemetry_flags_and_nan() {
    char buf[256];
    Measurement items[] = {{MEASURE_TEMP_C, 21.5}, {MEASURE_HUMIDITY, NAN}};
    Flag flags[] = {{MEASURE_BUTTON_PRESSED, true}};
    TEST_ASSERT_GREATER_THAN(0, buildTelemetryWithFlags(buf, sizeof(buf), 10, items, 2, flags, 1));
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"uptime_ms\":10,\"data\":{\"temp_c\":21.5,\"button_pressed\":true}}", buf);
}

static void test_parse_test_commands() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::Ok,
                      parse("{\"v\":1,\"id\":\"r\",\"name\":\"test_led_ring\",\"args\":{\"seconds\":10}}", cmd));
    TEST_ASSERT_EQUAL(10, cmd.testSeconds);
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"r\",\"name\":\"test_led_ring\",\"args\":{}}", cmd));
    TEST_ASSERT_EQUAL(TEST_LED_RING_SECONDS_DEFAULT, cmd.testSeconds);
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"r\",\"name\":\"test_led_ring\",\"args\":{\"seconds\":11}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"s\",\"name\":\"test_speaker\"}", cmd));
    TEST_ASSERT_EQUAL(TEST_SPEAKER_SECONDS_DEFAULT, cmd.testSeconds);
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"s\",\"name\":\"test_speaker\",\"args\":{\"seconds\":4}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"s\",\"name\":\"test_speaker\",\"args\":{\"seconds\":0}}", cmd));
}

static void test_parse_test_gps() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::Ok, parse("{\"v\":1,\"id\":\"g\",\"name\":\"test_gps\"}", cmd));
    TEST_ASSERT_EQUAL(TEST_GPS_MINUTES_DEFAULT, cmd.testMinutes);
    TEST_ASSERT_EQUAL(ParseResult::Ok,
                      parse("{\"v\":1,\"id\":\"g\",\"name\":\"test_gps\",\"args\":{\"minutes\":0}}", cmd));
    TEST_ASSERT_EQUAL(0, cmd.testMinutes);
    TEST_ASSERT_EQUAL(ParseResult::Ok,
                      parse("{\"v\":1,\"id\":\"g\",\"name\":\"test_gps\",\"args\":{\"minutes\":60}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"g\",\"name\":\"test_gps\",\"args\":{\"minutes\":61}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"g\",\"name\":\"test_gps\",\"args\":{\"minutes\":-1}}", cmd));
}

static void test_parse_diag() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::Ok,
                      parse("{\"v\":1,\"id\":\"d\",\"name\":\"diag\",\"args\":{\"component\":\"gps\"}}", cmd));
    TEST_ASSERT_EQUAL_STRING("gps", cmd.diagComponent);
    TEST_ASSERT_EQUAL(DIAG_SECONDS_DEFAULT, cmd.diagSeconds);
    TEST_ASSERT_EQUAL(
        ParseResult::Ok,
        parse("{\"v\":1,\"id\":\"d\",\"name\":\"diag\",\"args\":{\"component\":\"microphone\",\"seconds\":0}}", cmd));
    TEST_ASSERT_EQUAL_STRING("microphone", cmd.diagComponent);
    TEST_ASSERT_EQUAL(0, cmd.diagSeconds);
    // Unknown part, no part, too long
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"d\",\"name\":\"diag\",\"args\":{\"component\":\"imu\"}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parse("{\"v\":1,\"id\":\"d\",\"name\":\"diag\"}", cmd));
    TEST_ASSERT_EQUAL(
        ParseResult::InvalidArgs,
        parse("{\"v\":1,\"id\":\"d\",\"name\":\"diag\",\"args\":{\"component\":\"gps\",\"seconds\":601}}", cmd));
}

static void test_parse_play_phrase() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::Ok,
                      parse("{\"v\":1,\"id\":\"p\",\"name\":\"play_phrase\",\"args\":{\"phrase\":\"connected_low_energy\"}}",
                            cmd));
    TEST_ASSERT_EQUAL_STRING(PHRASE_CONNECTED_LOW_ENERGY, cmd.phrase);
    // Unknown phrase, no phrase
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs,
                      parse("{\"v\":1,\"id\":\"p\",\"name\":\"play_phrase\",\"args\":{\"phrase\":\"hallo\"}}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parse("{\"v\":1,\"id\":\"p\",\"name\":\"play_phrase\"}", cmd));
    TEST_ASSERT_EQUAL_STRING(ERROR_NOT_FOUND, "not_found");
}

static void test_parse_mode() {
    char mode[16];
    const char* low = "{\"v\":1,\"mode\":\"low_energy\"}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseMode(low, strlen(low), mode, sizeof(mode)));
    TEST_ASSERT_EQUAL_STRING(MODE_LOW_ENERGY, mode);
    const char* unlinked = "{\"v\":1,\"mode\":\"unlinked\"}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseMode(unlinked, strlen(unlinked), mode, sizeof(mode)));
    TEST_ASSERT_EQUAL_STRING(MODE_UNLINKED, mode);
    TEST_ASSERT_TRUE(isMode(MODE_CONNECTED));
    // Unknown mode, other version, no JSON: out stays empty
    const char* unknown = "{\"v\":1,\"mode\":\"sleeping\"}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseMode(unknown, strlen(unknown), mode, sizeof(mode)));
    TEST_ASSERT_EQUAL_STRING("", mode);
    const char* v2 = "{\"v\":2,\"mode\":\"unlinked\"}";
    TEST_ASSERT_EQUAL(ParseResult::UnsupportedVersion, parseMode(v2, strlen(v2), mode, sizeof(mode)));
    TEST_ASSERT_EQUAL(ParseResult::InvalidJson, parseMode("nee", 3, mode, sizeof(mode)));
}

static void test_parse_compass() {
    CompassMessage msg;
    const char* off = "{\"v\":1,\"mode\":\"off\"}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseCompass(off, strlen(off), msg));
    TEST_ASSERT_EQUAL_STRING(COMPASS_MODE_OFF, msg.mode);
    const char* north = "{\"v\":1,\"mode\":\"north\"}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseCompass(north, strlen(north), msg));
    TEST_ASSERT_EQUAL_STRING(COMPASS_MODE_NORTH, msg.mode);
    TEST_ASSERT_EQUAL(0, msg.radiusM);
    const char* target = "{\"v\":1,\"mode\":\"target\",\"lat_e6\":52123456,\"lon_e6\":-5123456,\"radius_m\":10}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseCompass(target, strlen(target), msg));
    TEST_ASSERT_EQUAL_STRING(COMPASS_MODE_TARGET, msg.mode);
    TEST_ASSERT_EQUAL_INT32(52123456, msg.latE6);
    TEST_ASSERT_EQUAL_INT32(-5123456, msg.lonE6);
    TEST_ASSERT_EQUAL(10, msg.radiusM);
    TEST_ASSERT_TRUE(isCompassMode(COMPASS_MODE_NORTH));
    TEST_ASSERT_FALSE(isCompassMode("quest"));

    // Round trip: what is kept in NVS parses back to the same message
    char buf[128];
    size_t len = buildCompass(buf, sizeof(buf), msg);
    TEST_ASSERT_GREATER_THAN(0, len);
    CompassMessage again;
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseCompass(buf, len, again));
    TEST_ASSERT_EQUAL_INT32(msg.latE6, again.latE6);
    TEST_ASSERT_EQUAL(msg.radiusM, again.radiusM);

    // Errors leave an empty mode
    const char* missing = "{\"v\":1,\"mode\":\"target\",\"lat_e6\":52123456,\"lon_e6\":5123456}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCompass(missing, strlen(missing), msg));
    TEST_ASSERT_EQUAL_STRING("", msg.mode);
    const char* radius = "{\"v\":1,\"mode\":\"target\",\"lat_e6\":52123456,\"lon_e6\":5123456,\"radius_m\":31}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCompass(radius, strlen(radius), msg));
    const char* lat = "{\"v\":1,\"mode\":\"target\",\"lat_e6\":90000001,\"lon_e6\":5123456,\"radius_m\":10}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCompass(lat, strlen(lat), msg));
    const char* quest = "{\"v\":1,\"mode\":\"quest\"}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCompass(quest, strlen(quest), msg));
    const char* v2 = "{\"v\":2,\"mode\":\"off\"}";
    TEST_ASSERT_EQUAL(ParseResult::UnsupportedVersion, parseCompass(v2, strlen(v2), msg));
    TEST_ASSERT_EQUAL(ParseResult::InvalidJson, parseCompass("nee", 3, msg));
}

static void test_parse_calibrate_compass() {
    Command cmd;
    const char* plain = "{\"v\":1,\"id\":\"c1\",\"name\":\"calibrate_compass\",\"args\":{}}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseCommand(plain, strlen(plain), cmd));
    TEST_ASSERT_EQUAL(CALIBRATE_COMPASS_SECONDS_DEFAULT, cmd.calibrateSeconds);
    const char* longest = "{\"v\":1,\"id\":\"c2\",\"name\":\"calibrate_compass\",\"args\":{\"seconds\":60}}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseCommand(longest, strlen(longest), cmd));
    TEST_ASSERT_EQUAL(60, cmd.calibrateSeconds);
    const char* tooShort = "{\"v\":1,\"id\":\"c3\",\"name\":\"calibrate_compass\",\"args\":{\"seconds\":9}}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCommand(tooShort, strlen(tooShort), cmd));
    const char* tooLong = "{\"v\":1,\"id\":\"c4\",\"name\":\"calibrate_compass\",\"args\":{\"seconds\":61}}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCommand(tooLong, strlen(tooLong), cmd));
}

static void test_parse_align_ring() {
    Command cmd;
    const char* steps[] = {ALIGN_RING_STEP_START, ALIGN_RING_STEP_CONFIRM, ALIGN_RING_STEP_CANCEL};
    for (const char* step : steps) {
        char json[96];
        snprintf(json, sizeof(json), "{\"v\":1,\"id\":\"a1\",\"name\":\"align_ring\",\"args\":{\"step\":\"%s\"}}", step);
        TEST_ASSERT_EQUAL(ParseResult::Ok, parseCommand(json, strlen(json), cmd));
        TEST_ASSERT_EQUAL_STRING(step, cmd.alignStep);
    }
    const char* missing = "{\"v\":1,\"id\":\"a2\",\"name\":\"align_ring\",\"args\":{}}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCommand(missing, strlen(missing), cmd));
    TEST_ASSERT_EQUAL_STRING("a2", cmd.id);
    const char* unknown = "{\"v\":1,\"id\":\"a3\",\"name\":\"align_ring\",\"args\":{\"step\":\"stop\"}}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCommand(unknown, strlen(unknown), cmd));
    const char* tooLong = "{\"v\":1,\"id\":\"a4\",\"name\":\"align_ring\",\"args\":{\"step\":\"confirmed\"}}";
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCommand(tooLong, strlen(tooLong), cmd));
}

static void test_parse_signal() {
    Command cmd;
    const char* colors[] = {SIGNAL_COLOR_FIRE, SIGNAL_COLOR_WIND, SIGNAL_COLOR_ICE, SIGNAL_COLOR_WATER};
    for (const char* color : colors) {
        char json[128];
        snprintf(json, sizeof(json),
                 "{\"v\":1,\"id\":\"s1\",\"name\":\"signal\",\"args\":{\"pattern\":\"contact\",\"color\":\"%s\"}}",
                 color);
        TEST_ASSERT_EQUAL(ParseResult::Ok, parseCommand(json, strlen(json), cmd));
        TEST_ASSERT_EQUAL_STRING(SIGNAL_PATTERN_CONTACT, cmd.signalPattern);
        TEST_ASSERT_EQUAL_STRING(color, cmd.signalColor);
    }
    const char* invalid[] = {
        "{\"v\":1,\"id\":\"s2\",\"name\":\"signal\",\"args\":{\"pattern\":\"contact\",\"color\":\"lavender\"}}",
        "{\"v\":1,\"id\":\"s2\",\"name\":\"signal\",\"args\":{\"pattern\":\"blink\",\"color\":\"wind\"}}",
        "{\"v\":1,\"id\":\"s2\",\"name\":\"signal\",\"args\":{\"color\":\"wind\"}}",
        "{\"v\":1,\"id\":\"s2\",\"name\":\"signal\",\"args\":{\"pattern\":\"contact\"}}",
    };
    for (const char* json : invalid) {
        TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseCommand(json, strlen(json), cmd));
        TEST_ASSERT_EQUAL_STRING("s2", cmd.id);
    }
    TEST_ASSERT_EQUAL_STRING(ERROR_INVALID_ARGS, errorCode(ParseResult::InvalidArgs));
}

/** A chunk of `seconds` lines: still, then walk, then run; 1 step per second while walking, 3 while running. */
static LogChunk sampleChunk(uint8_t seconds) {
    LogChunk chunk;
    memset(&chunk, 0, sizeof(chunk));
    strcpy(chunk.sessionId, "3f9a1c2e");
    chunk.seq = 12;
    chunk.bootEpoch = 1762500000;
    chunk.startMs = 720000;
    chunk.seconds = seconds;
    for (uint8_t i = 0; i < seconds; i++) {
        chunk.activity[i] = i < 2 ? ACTIVITY_STILL : (i < 4 ? ACTIVITY_WALK : ACTIVITY_RUN);
        chunk.steps[i] = i < 2 ? 0 : (i < 4 ? 1 : 3);
    }
    return chunk;
}

static void test_build_log_chunk() {
    // The same string is checked against the backend model in backend/tests/test_contract.py
    LogChunk chunk = sampleChunk(6);
    chunk.signalCount = 1;
    chunk.signals[0] = emptyLogSignal(0);
    chunk.signals[0].gpsSats = 7;
    chunk.signals[0].tempC = 12.3f;
    chunk.signals[0].humidity = 81.24f;
    chunk.signals[0].wifiRssi = -71;
    chunk.signals[0].batteryPct = 88;
    chunk.signals[0].targetDistanceM = 42;
    char buf[LOG_CHUNK_PAYLOAD_SIZE];
    TEST_ASSERT_GREATER_THAN(0, buildLogChunk(buf, sizeof(buf), chunk));
    TEST_ASSERT_EQUAL_STRING(
        "{\"v\":1,\"session_id\":\"3f9a1c2e\",\"seq\":12,\"boot_epoch\":1762500000,\"start_ms\":720000,"
        "\"activity\":\"sswwrr\",\"steps\":[0,0,1,1,3,3],\"signals\":[{\"t\":0,\"gps_sats\":7,\"temp_c\":12.3,"
        "\"humidity\":81.2,\"wifi_rssi\":-71,\"battery_pct\":88,\"target_distance_m\":42}]}",
        buf);
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, 40, chunk));
}

static void test_log_chunk_without_time_and_values() {
    LogChunk chunk = sampleChunk(2);
    chunk.bootEpoch = 0;  // no clock time: null
    chunk.signalCount = 2;
    chunk.signals[0] = emptyLogSignal(0);
    chunk.signals[0].wifiRssi = LOG_WIFI_NOT_VISIBLE;  // searched, not visible: null
    chunk.signals[1] = emptyLogSignal(1);
    chunk.signals[1].tempC = 120.0f;  // outside the limits: left out
    chunk.signals[1].wifiRssi = -20;
    char buf[256];
    TEST_ASSERT_GREATER_THAN(0, buildLogChunk(buf, sizeof(buf), chunk));
    TEST_ASSERT_EQUAL_STRING(
        "{\"v\":1,\"session_id\":\"3f9a1c2e\",\"seq\":12,\"boot_epoch\":null,\"start_ms\":720000,"
        "\"activity\":\"ss\",\"steps\":[0,0],\"signals\":[{\"t\":0,\"wifi_rssi\":null},{\"t\":1,\"wifi_rssi\":-20}]}",
        buf);
}

static void test_invalid_log_chunks_are_not_built() {
    char buf[LOG_CHUNK_PAYLOAD_SIZE];
    LogChunk chunk = sampleChunk(10);
    strcpy(chunk.sessionId, "3F9A1C2E");  // uppercase
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
    chunk = sampleChunk(10);
    chunk.activity[3] = 'x';
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
    chunk = sampleChunk(10);
    chunk.steps[0] = LOG_STEPS_MAX + 1;
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
    chunk = sampleChunk(0);
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
    chunk = sampleChunk(10);
    chunk.bootEpoch = 1000;  // before NTP is impossible: 0 means no time
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
    chunk = sampleChunk(10);
    chunk.signalCount = 2;
    chunk.signals[0] = emptyLogSignal(5);
    chunk.signals[1] = emptyLogSignal(5);  // not increasing
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
    chunk.signals[1] = emptyLogSignal(10);  // after the last second
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
    chunk.signalCount = LOG_CHUNK_MAX_SIGNALS + 1;
    TEST_ASSERT_EQUAL(0, buildLogChunk(buf, sizeof(buf), chunk));
}

static void test_full_log_chunk_fits_the_buffer() {
    // 60 seconds with 2-digit steps, 6 signals with every key at its longest value
    LogChunk chunk = sampleChunk(LOG_CHUNK_MAX_SECONDS);
    chunk.seq = LOG_SEQ_MAX;
    chunk.bootEpoch = LOG_BOOT_EPOCH_MAX;
    chunk.startMs = 4294967295u;
    for (int i = 0; i < LOG_CHUNK_MAX_SECONDS; i++) chunk.steps[i] = LOG_STEPS_MAX;
    chunk.signalCount = LOG_CHUNK_MAX_SIGNALS;
    for (int i = 0; i < LOG_CHUNK_MAX_SIGNALS; i++) {
        LogSignal& s = chunk.signals[i];
        s = emptyLogSignal(static_cast<uint8_t>(i * LOG_SIGNAL_INTERVAL_S + 9));
        s.gpsSats = LOG_GPS_SATS_MAX;
        s.tempC = -39.9f;
        s.humidity = 99.9f;
        s.wifiRssi = LOG_WIFI_RSSI_MIN;
        s.batteryPct = LOG_BATTERY_PCT_MAX;
        s.targetDistanceM = LOG_TARGET_DISTANCE_M_MAX;
    }
    char buf[LOG_CHUNK_PAYLOAD_SIZE];
    size_t length = buildLogChunk(buf, sizeof(buf), chunk);
    TEST_ASSERT_GREATER_THAN(0, length);
    TEST_ASSERT_LESS_THAN(2048, length);  // the outgoing MQTT buffer of mqtt_link
}

static void test_parse_log_chunk_ack() {
    LogChunkAck ack;
    const char* ok = "{\"v\":1,\"session_id\":\"3f9a1c2e\",\"seq\":12}";
    TEST_ASSERT_EQUAL(ParseResult::Ok, parseLogChunkAck(ok, strlen(ok), ack));
    TEST_ASSERT_EQUAL_STRING("3f9a1c2e", ack.sessionId);
    TEST_ASSERT_EQUAL_UINT32(12, ack.seq);
    const char* invalid[] = {
        "{\"v\":1,\"session_id\":\"3f9a1c2\",\"seq\":12}",
        "{\"v\":1,\"session_id\":\"3f9a1c2e\",\"seq\":-1}",
        "{\"v\":1,\"session_id\":\"3f9a1c2e\"}",
        "{\"v\":1,\"session_id\":\"3f9a1c2e\",\"seq\":\"12\"}",
    };
    for (const char* json : invalid) {
        TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parseLogChunkAck(json, strlen(json), ack));
        TEST_ASSERT_EQUAL_STRING("", ack.sessionId);
    }
    const char* oldVersion = "{\"v\":2,\"session_id\":\"3f9a1c2e\",\"seq\":12}";
    TEST_ASSERT_EQUAL(ParseResult::UnsupportedVersion, parseLogChunkAck(oldVersion, strlen(oldVersion), ack));
    TEST_ASSERT_EQUAL(ParseResult::InvalidJson, parseLogChunkAck("{", 1, ack));
}

static void test_build_diag_and_log_component() {
    char buf[512];
    const char* lines[] = {"$GPGSV,1,1,01,05,40,083,30*45"};
    DiagField fields[] = {{"sats_used", 3, nullptr}, {"utc", 0, "12:00:01"}, {"hdop", NAN, nullptr}};
    TEST_ASSERT_TRUE(buildDiag(buf, sizeof(buf), "gps", 1500, fields, 3, "nmea", lines, 1) > 0);
    TEST_ASSERT_EQUAL_STRING(
        "{\"v\":1,\"component\":\"gps\",\"uptime_ms\":1500,\"data\":{\"sats_used\":3,\"utc\":\"12:00:01\","
        "\"nmea\":[\"$GPGSV,1,1,01,05,40,083,30*45\"]}}",
        buf);
    TEST_ASSERT_EQUAL(0, buildDiag(buf, 20, "gps", 1, fields, 3));

    TEST_ASSERT_TRUE(buildLog(buf, sizeof(buf), LogLevel::Info, "hallo", COMPONENT_GPS) > 0);
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"level\":\"info\",\"msg\":\"hallo\",\"component\":\"gps\"}", buf);
    TEST_ASSERT_TRUE(buildLog(buf, sizeof(buf), LogLevel::Info, "hallo") > 0);
    TEST_ASSERT_EQUAL_STRING("{\"v\":1,\"level\":\"info\",\"msg\":\"hallo\"}", buf);
}

static void test_parse_errors() {
    Command cmd;
    TEST_ASSERT_EQUAL(ParseResult::InvalidJson, parse("{kapot", cmd));
    TEST_ASSERT_EQUAL(ParseResult::UnsupportedVersion, parse("{\"v\":2,\"id\":\"x\",\"name\":\"blink\"}", cmd));
    TEST_ASSERT_EQUAL_STRING("x", cmd.id);
    TEST_ASSERT_EQUAL(ParseResult::UnknownCommand, parse("{\"v\":1,\"id\":\"x\",\"name\":\"dans\"}", cmd));
    TEST_ASSERT_EQUAL(ParseResult::InvalidArgs, parse("{\"v\":1,\"id\":\"x\",\"name\":\"blink\",\"args\":{\"times\":99}}", cmd));
    TEST_ASSERT_EQUAL_STRING(ERROR_INVALID_ARGS, errorCode(ParseResult::InvalidArgs));
    TEST_ASSERT_NULL(errorCode(ParseResult::Ok));
}

static void test_provisioning() {
    const char* json =
        "{\"provision\":{\"wifi_ssid\":\"thuis\",\"wifi_password\":\"geheim\",\"mqtt_uri\":\"mqtt://10.0.0.2:1884\","
        "\"device_id\":\"keuken-1\",\"mqtt_username\":\"keuken-1\",\"mqtt_password\":\"pw\"}}";
    DeviceConfig cfg;
    const char* field = nullptr;
    TEST_ASSERT_EQUAL(ProvisionResult::Ok, parseProvisioning(json, strlen(json), cfg, &field));
    TEST_ASSERT_EQUAL_STRING("mqtt://10.0.0.2:1884", cfg.mqttUri);
    TEST_ASSERT_TRUE(cfg.isComplete());

    const char* missing = "{\"provision\":{\"wifi_ssid\":\"thuis\"}}";
    TEST_ASSERT_EQUAL(ProvisionResult::MissingField, parseProvisioning(missing, strlen(missing), cfg, &field));
    TEST_ASSERT_EQUAL_STRING("mqtt_uri", field);
    TEST_ASSERT_EQUAL_STRING("mqtt://10.0.0.2:1884", cfg.mqttUri);  // unchanged on error
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_topic);
    RUN_TEST(test_telemetry);
    RUN_TEST(test_live);
    RUN_TEST(test_full_live_message_fits_the_buffer);
    RUN_TEST(test_info_optional_fields);
    RUN_TEST(test_status_info_log_ack);
    RUN_TEST(test_parse_blink);
    RUN_TEST(test_parse_ping);
    RUN_TEST(test_parse_live);
    RUN_TEST(test_components);
    RUN_TEST(test_telemetry_flags_and_nan);
    RUN_TEST(test_parse_test_commands);
    RUN_TEST(test_parse_test_gps);
    RUN_TEST(test_parse_diag);
    RUN_TEST(test_parse_play_phrase);
    RUN_TEST(test_parse_mode);
    RUN_TEST(test_parse_compass);
    RUN_TEST(test_parse_calibrate_compass);
    RUN_TEST(test_parse_align_ring);
    RUN_TEST(test_parse_signal);
    RUN_TEST(test_build_log_chunk);
    RUN_TEST(test_log_chunk_without_time_and_values);
    RUN_TEST(test_invalid_log_chunks_are_not_built);
    RUN_TEST(test_full_log_chunk_fits_the_buffer);
    RUN_TEST(test_parse_log_chunk_ack);
    RUN_TEST(test_build_diag_and_log_component);
    RUN_TEST(test_parse_errors);
    RUN_TEST(test_provisioning);
    return UNITY_END();
}
