#include "serial_console.h"

#include <Arduino.h>
#include <ArduinoJson.h>

#include "config_store.h"

namespace serial_console {

namespace {
char line[768];  // a provisioning message with every field at its maximum length (incl. ota_password) fits
size_t lineLen = 0;
bool overflow = false;

void handleLine(const DeviceConfig& current) {
    JsonDocument doc;
    if (deserializeJson(doc, line, lineLen)) {
        return;  // not for us
    }
    if (doc["hello"].is<bool>()) {
        JsonDocument reply;
        JsonObject hello = reply["hello"].to<JsonObject>();
        hello["app"] = APP_SLUG;
        hello["firmware"] = FIRMWARE_VERSION;
        hello["device_id"] = current.deviceId;
        hello["configured"] = current.isComplete();
        serializeJson(reply, Serial);
        Serial.println();
    } else if (doc["provision"].is<JsonObject>()) {
        char reply[128];
        bool ok = applyProvisioning(line, lineLen, reply, sizeof(reply));
        Serial.println(reply);
        if (ok) {
            Serial.flush();
            delay(200);
            ESP.restart();
        }
    } else if (doc["factory_reset"].is<bool>()) {
        config_store::clear();
        Serial.println("{\"factory_reset\":true}");
        Serial.flush();
        delay(200);
        ESP.restart();
    }
}
}  // namespace

bool applyProvisioning(const char* json, size_t len, char* reply, size_t replySize) {
    DeviceConfig cfg;
    const char* field = nullptr;
    ProvisionResult result = parseProvisioning(json, len, cfg, &field);
    if (result != ProvisionResult::Ok) {
        const char* reason = result == ProvisionResult::MissingField ? "missing_field"
                             : result == ProvisionResult::TooLong    ? "too_long"
                                                                     : "invalid_json";
        snprintf(reply, replySize, "{\"provisioned\":false,\"error\":\"%s\",\"field\":\"%s\"}", reason, field ? field : "");
        return false;
    }
    if (!config_store::save(cfg)) {
        snprintf(reply, replySize, "{\"provisioned\":false,\"error\":\"storage\"}");
        return false;
    }
    snprintf(reply, replySize, "{\"provisioned\":true,\"device_id\":\"%s\"}", cfg.deviceId);
    return true;
}

void maintain(const DeviceConfig& current) {
    while (Serial.available()) {
        char c = static_cast<char>(Serial.read());
        if (c == '\r') {
            continue;
        }
        if (c == '\n') {
            if (!overflow && lineLen > 0) {
                line[lineLen] = '\0';
                handleLine(current);
            }
            lineLen = 0;
            overflow = false;
        } else if (lineLen < sizeof(line) - 1) {
            line[lineLen++] = c;
        } else {
            overflow = true;
        }
    }
}

}  // namespace serial_console
