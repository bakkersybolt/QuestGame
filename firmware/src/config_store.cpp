#include "config_store.h"

#include <Preferences.h>

namespace config_store {

namespace {
constexpr const char* NAMESPACE = "device";
constexpr const char* MODE_KEY = "mode";
constexpr const char* COMPASS_KEY = "compass";
constexpr const char* COMPASS_CAL_KEY = "compass_cal";
constexpr const char* RING_ALIGN_KEY = "ring_align";

void readString(Preferences& prefs, const char* key, char* dst, size_t size) {
    size_t n = prefs.getString(key, dst, size);
    if (n == 0) {
        dst[0] = '\0';
    }
}
}  // namespace

bool load(DeviceConfig& cfg) {
    cfg.clear();
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, true)) {
        return false;
    }
    readString(prefs, "wifi_ssid", cfg.wifiSsid, sizeof(cfg.wifiSsid));
    readString(prefs, "wifi_pass", cfg.wifiPassword, sizeof(cfg.wifiPassword));
    readString(prefs, "mqtt_uri", cfg.mqttUri, sizeof(cfg.mqttUri));
    readString(prefs, "device_id", cfg.deviceId, sizeof(cfg.deviceId));
    readString(prefs, "mqtt_user", cfg.mqttUsername, sizeof(cfg.mqttUsername));
    readString(prefs, "mqtt_pass", cfg.mqttPassword, sizeof(cfg.mqttPassword));
    if (prefs.isKey("ota_pass")) {  // optional; older devices have no key (avoids an NVS error in the log)
        readString(prefs, "ota_pass", cfg.otaPassword, sizeof(cfg.otaPassword));
    }
    prefs.end();
    return cfg.isComplete();
}

bool save(const DeviceConfig& cfg) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, false)) {
        return false;
    }
    bool ok = prefs.putString("wifi_ssid", cfg.wifiSsid) > 0;
    prefs.putString("wifi_pass", cfg.wifiPassword);  // may be empty (open network)
    ok = ok && prefs.putString("mqtt_uri", cfg.mqttUri) > 0;
    ok = ok && prefs.putString("device_id", cfg.deviceId) > 0;
    ok = ok && prefs.putString("mqtt_user", cfg.mqttUsername) > 0;
    ok = ok && prefs.putString("mqtt_pass", cfg.mqttPassword) > 0;
    if (cfg.otaPassword[0]) {
        ok = ok && prefs.putString("ota_pass", cfg.otaPassword) > 0;
    } else if (prefs.isKey("ota_pass")) {
        prefs.remove("ota_pass");  // provisioned without OTA password: OTA off
    }
    prefs.end();
    return ok;
}

void clear() {
    Preferences prefs;
    if (prefs.begin(NAMESPACE, false)) {
        prefs.clear();
        prefs.end();
    }
}

bool loadMode(char* out, size_t size) {
    out[0] = '\0';
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, true)) {
        return false;
    }
    if (prefs.isKey(MODE_KEY)) {  // no key on a new device (avoids an NVS error in the log)
        readString(prefs, MODE_KEY, out, size);
    }
    prefs.end();
    return out[0] != '\0';
}

bool saveMode(const char* mode) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, false)) {
        return false;
    }
    bool ok = prefs.putString(MODE_KEY, mode) > 0;
    prefs.end();
    return ok;
}

bool loadCompass(char* out, size_t size) {
    out[0] = '\0';
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, true)) {
        return false;
    }
    if (prefs.isKey(COMPASS_KEY)) {
        readString(prefs, COMPASS_KEY, out, size);
    }
    prefs.end();
    return out[0] != '\0';
}

bool saveCompass(const char* json) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, false)) {
        return false;
    }
    bool ok = prefs.putString(COMPASS_KEY, json) > 0;
    prefs.end();
    return ok;
}

bool loadCompassCalibration(compass_math::Calibration& out) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, true)) {
        return false;
    }
    bool ok = prefs.isKey(COMPASS_CAL_KEY) &&
              prefs.getBytesLength(COMPASS_CAL_KEY) == sizeof(compass_math::Calibration) &&
              prefs.getBytes(COMPASS_CAL_KEY, &out, sizeof(out)) == sizeof(out);
    prefs.end();
    return ok;
}

bool saveCompassCalibration(const compass_math::Calibration& cal) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, false)) {
        return false;
    }
    bool ok = prefs.putBytes(COMPASS_CAL_KEY, &cal, sizeof(cal)) == sizeof(cal);
    prefs.end();
    return ok;
}

bool loadRingAlignment(compass_math::Alignment& out) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, true)) {
        return false;
    }
    bool ok = prefs.isKey(RING_ALIGN_KEY) &&
              prefs.getBytesLength(RING_ALIGN_KEY) == sizeof(compass_math::Alignment) &&
              prefs.getBytes(RING_ALIGN_KEY, &out, sizeof(out)) == sizeof(out);
    prefs.end();
    return ok;
}

bool saveRingAlignment(const compass_math::Alignment& alignment) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, false)) {
        return false;
    }
    bool ok = prefs.putBytes(RING_ALIGN_KEY, &alignment, sizeof(alignment)) == sizeof(alignment);
    prefs.end();
    return ok;
}

}  // namespace config_store
