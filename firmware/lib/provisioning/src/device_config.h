#pragma once

#include <stddef.h>

// The settings a device needs to reach the broker. Stored in NVS (flash), never in the source code.
// Set once per device over USB (tools/provision_device.py) or BLE (when BLE_PROVISIONING=1).

struct DeviceConfig {
    char wifiSsid[33];
    char wifiPassword[65];
    char mqttUri[128];  // mqtt://192.168.1.10:1884 (dev) or wss://<domain>/mqtt (production)
    char deviceId[40];
    char mqttUsername[40];
    char mqttPassword[80];

    /** Everything needed to connect is filled (an open wifi network has an empty password). */
    bool isComplete() const;
    void clear();
};

enum class ProvisionResult { Ok, InvalidJson, MissingField, TooLong };

/**
 * Parses {"provision": {"wifi_ssid": ..., "wifi_password": ..., "mqtt_uri": ..., "device_id": ...,
 * "mqtt_username": ..., "mqtt_password": ...}} into `out`. On an error `field` names the culprit.
 * Free of Arduino code: tested natively in test/test_contract/.
 */
ProvisionResult parseProvisioning(const char* json, size_t len, DeviceConfig& out, const char** field);
