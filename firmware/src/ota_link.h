#pragma once

#include "device_config.h"

// Updates over the home network with ArduinoOTA (`pio run -e ota -t upload`, espota on port 3232).
// Hostname = device id, so the laptop finds the device as <device_id>.local. The password comes from NVS
// (DeviceConfig.otaPassword, set with tools/provision_device.py); without a password OTA stays off.
//
// mDNS is started here, in one place: broker_discovery (env:dev) uses the same responder via mdnsReady().
// The upload itself runs inside ArduinoOTA.handle() and blocks loop() for its duration (library design);
// the progress callback keeps the led going. esp-mqtt keeps running in its own task meanwhile.
namespace ota_link {

/** Remembers the settings; `cfg` must live as long as the program (the global config in main.cpp). */
void begin(const DeviceConfig& cfg);
/** Call from loop(): starts mDNS/OTA after the first wifi connection, then handles OTA requests. */
void maintain();
/** True while an update is being received. */
bool updating();
/** True once the mDNS responder runs (hostname <device_id>.local). */
bool mdnsReady();

}  // namespace ota_link
