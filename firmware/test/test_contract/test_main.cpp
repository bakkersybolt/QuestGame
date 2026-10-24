// Native tests of the contract code: `pio test -e native` (runs on the laptop, no ESP32 needed).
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
    RUN_TEST(test_status_info_log_ack);
    RUN_TEST(test_parse_blink);
    RUN_TEST(test_parse_errors);
    RUN_TEST(test_provisioning);
    return UNITY_END();
}
