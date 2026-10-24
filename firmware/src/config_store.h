#pragma once

#include "device_config.h"

// Keeps the DeviceConfig in NVS (namespace "device"); survives flashing new firmware.
namespace config_store {

/** Loads the stored settings; false when the device is not (completely) set up. */
bool load(DeviceConfig& cfg);
bool save(const DeviceConfig& cfg);
/** Removes the settings ("factory reset"); the device waits for provisioning after a restart. */
void clear();

}  // namespace config_store
