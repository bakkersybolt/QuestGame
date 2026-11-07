#pragma once

#include <stddef.h>

#include "compass_math.h"
#include "device_config.h"

// Keeps the DeviceConfig, the mode of the head and the compass (message, calibration, ring alignment) in NVS (namespace "device"); survives flashing new firmware.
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

/**
 * The last message of the topic `compass` (JSON as built by contract::buildCompass: mode and target, never the
 * position of the device) into `out`; false when none is stored.
 */
bool loadCompass(char* out, size_t size);
bool saveCompass(const char* json);

/** The calibration of the compass (offset and scale per axis); false when none is stored. */
bool loadCompassCalibration(compass_math::Calibration& out);
bool saveCompassCalibration(const compass_math::Calibration& cal);

/** The alignment of the led ring (align_ring: tube axis and led 0); false when none is stored. */
bool loadRingAlignment(compass_math::Alignment& out);
bool saveRingAlignment(const compass_math::Alignment& alignment);

}  // namespace config_store
