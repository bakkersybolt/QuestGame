// Native tests of lib/provisioning for the optional OTA password (`pio test -e native`).
#include <stdio.h>
#include <string.h>
#include <unity.h>

#include "device_config.h"

void setUp() {}
void tearDown() {}

static const char* BASE =
    "\"wifi_ssid\":\"thuis\",\"mqtt_uri\":\"mqtt://10.0.0.2:1884\",\"device_id\":\"keuken-1\","
    "\"mqtt_username\":\"keuken-1\",\"mqtt_password\":\"pw\"";

static ProvisionResult parse(const char* extra, DeviceConfig& cfg, const char** field) {
    char json[512];
    snprintf(json, sizeof(json), "{\"provision\":{%s%s}}", BASE, extra);
    return parseProvisioning(json, strlen(json), cfg, field);
}

static void test_ota_password_is_stored() {
    DeviceConfig cfg;
    const char* field = nullptr;
    TEST_ASSERT_EQUAL(ProvisionResult::Ok, parse(",\"ota_password\":\"lang-en-geheim\"", cfg, &field));
    TEST_ASSERT_EQUAL_STRING("lang-en-geheim", cfg.otaPassword);
    TEST_ASSERT_TRUE(cfg.isComplete());
}

static void test_ota_password_is_optional() {
    DeviceConfig cfg;
    const char* field = nullptr;
    TEST_ASSERT_EQUAL(ProvisionResult::Ok, parse("", cfg, &field));
    TEST_ASSERT_EQUAL_STRING("", cfg.otaPassword);
    TEST_ASSERT_TRUE(cfg.isComplete());  // a device without OTA password still connects
    TEST_ASSERT_EQUAL(ProvisionResult::Ok, parse(",\"ota_password\":\"\"", cfg, &field));
    TEST_ASSERT_EQUAL_STRING("", cfg.otaPassword);
}

static void test_ota_password_max_length() {
    char extra[128];
    char value[66];
    memset(value, 'a', 64);
    value[64] = '\0';
    DeviceConfig cfg;
    const char* field = nullptr;
    snprintf(extra, sizeof(extra), ",\"ota_password\":\"%s\"", value);
    TEST_ASSERT_EQUAL(ProvisionResult::Ok, parse(extra, cfg, &field));
    TEST_ASSERT_EQUAL(64, strlen(cfg.otaPassword));

    value[64] = 'a';
    value[65] = '\0';
    snprintf(extra, sizeof(extra), ",\"ota_password\":\"%s\"", value);
    TEST_ASSERT_EQUAL(ProvisionResult::TooLong, parse(extra, cfg, &field));
    TEST_ASSERT_EQUAL_STRING("ota_password", field);
    TEST_ASSERT_EQUAL(64, strlen(cfg.otaPassword));  // unchanged on error
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_ota_password_is_stored);
    RUN_TEST(test_ota_password_is_optional);
    RUN_TEST(test_ota_password_max_length);
    return UNITY_END();
}
