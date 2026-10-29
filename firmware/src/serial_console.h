#pragma once

#include "device_config.h"

// Commands over USB, one JSON object per line (115200 baud). Used by tools/provision_device.py:
//   {"hello":true}                       -> {"hello":{"app":...,"firmware":...,"device_id":...,"configured":...}}
//   {"provision":{"wifi_ssid":...,...}}  -> {"provisioned":true} and a restart, or {"provisioned":false,"error":...}
//                                           (optional "ota_password" turns on updates over the network)
//   {"factory_reset":true}               -> {"factory_reset":true} and a restart without settings
namespace serial_console {

void maintain(const DeviceConfig& current);

/** Handles a provisioning message (from USB or BLE); stores it and returns the JSON reply. */
bool applyProvisioning(const char* json, size_t len, char* reply, size_t replySize);

}  // namespace serial_console
