#pragma once

#include <stddef.h>

#include "device_config.h"

// Keeps the DeviceConfig and the mode of the head in NVS (namespace "device"); survives flashing new firmware.
// A factory reset (clear) removes the mode too: the head starts as unlinked again.
namespace config_store {

/** Loads the stored settings; false when the device is not (completely) set up. */
bool load(DeviceConfig& cfg);
bool save(const DeviceConfig& cfg);
/** Removes the settings ("factory reset"); the device waits for provisioning after a restart. */
void clear();

/** The last mode of the head (topic `mode`) into `out`; false (and `out` empty) when none is stored. */
bool loadMode(char* out, size_t size);
bool saveMode(const char* mode);

}  // namespace config_store
