#include "device_config.h"

#include <ArduinoJson.h>
#include <string.h>

namespace {

struct Field {
    const char* key;
    char* dst;
    size_t size;
    bool required;
};

}  // namespace

bool DeviceConfig::isComplete() const {
    return wifiSsid[0] && mqttUri[0] && deviceId[0] && mqttUsername[0] && mqttPassword[0];
}

void DeviceConfig::clear() {
    memset(this, 0, sizeof(*this));
}

ProvisionResult parseProvisioning(const char* json, size_t len, DeviceConfig& out, const char** field) {
    *field = nullptr;
    JsonDocument doc;
    if (deserializeJson(doc, json, len)) {
        return ProvisionResult::InvalidJson;
    }
    JsonObject p = doc["provision"];
    if (p.isNull()) {
        return ProvisionResult::InvalidJson;
    }

    DeviceConfig cfg;
    cfg.clear();
    const Field fields[] = {
        {"wifi_ssid", cfg.wifiSsid, sizeof(cfg.wifiSsid), true},
        {"wifi_password", cfg.wifiPassword, sizeof(cfg.wifiPassword), false},
        {"mqtt_uri", cfg.mqttUri, sizeof(cfg.mqttUri), true},
        {"device_id", cfg.deviceId, sizeof(cfg.deviceId), true},
        {"mqtt_username", cfg.mqttUsername, sizeof(cfg.mqttUsername), true},
        {"mqtt_password", cfg.mqttPassword, sizeof(cfg.mqttPassword), true},
        {"ota_password", cfg.otaPassword, sizeof(cfg.otaPassword), false},
    };
    for (const Field& f : fields) {
        const char* value = p[f.key] | "";
        if (f.required && value[0] == '\0') {
            *field = f.key;
            return ProvisionResult::MissingField;
        }
        if (strlen(value) >= f.size) {
            *field = f.key;
            return ProvisionResult::TooLong;
        }
        strcpy(f.dst, value);
    }
    out = cfg;
    return ProvisionResult::Ok;
}
