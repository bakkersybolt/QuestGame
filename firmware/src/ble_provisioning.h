#pragma once

// Provisioning over Bluetooth LE: off by default. Switch on when the design asks for it (skill device-koppeling):
//   1. platformio.ini: BLE_PROVISIONING=1 and h2zero/NimBLE-Arduino in lib_deps
//   2. A phone or the browser (Web Bluetooth) writes the same JSON as tools/provision_device.py to the
//      config characteristic; the reply comes as a notification on the status characteristic.
// The device only advertises while it is not set up, so a configured device cannot be taken over.
namespace ble_provisioning {

constexpr const char* SERVICE_UUID = "6f1a0001-5e8c-4b8a-9d55-3c2f1a7e0b10";
constexpr const char* CONFIG_CHAR_UUID = "6f1a0002-5e8c-4b8a-9d55-3c2f1a7e0b10";
constexpr const char* STATUS_CHAR_UUID = "6f1a0003-5e8c-4b8a-9d55-3c2f1a7e0b10";

void begin();
void maintain();

}  // namespace ble_provisioning
