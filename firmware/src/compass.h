#pragma once

#include <stddef.h>
#include <stdint.h>

#include "compass_math.h"
#include "messages.h"

// The compass of the communicator: the led ring as a compass needle (contract topic `compass`, retained).
//   off      the ring belongs to the head
//   north    ice blue needle towards geographic north
//   target   gold needle towards the target; without a GPS fix a faint gold led runs around; within radius_m the
//            ring pulses green
// The last message is kept in NVS (config_store), so the ring keeps pointing outside without wifi. The heading is
// tilt compensated (lib/compass) with the calibration from `calibrate_compass` (also in NVS). The ring order is
// tests > calibration > unlinked (head) > compass > head; the head asks ownsRing() before it paints.
//
// Privacy: the GPS position (setPosition) stays in memory only. It is never logged, sent or stored; only the
// distance and bearing to the target go out as measurements (target_distance_m, target_bearing_deg).
namespace compass {

/** Loads the calibration and the last message from NVS; call before sensors::begin(). */
void begin();
/** Calibration steps and the ring (about 50 frames per second); never blocks. */
void maintain();

/** A message of the topic `compass` (also the retained one after every connect): stored when it changed. */
void onMessage(const contract::CompassMessage& message);

/**
 * A reading of the magnetometer (uT) and the accelerometer (any unit, pointing up at rest; zero vector when the
 * IMU is missing), in the axes of the sensor board. Called by sensors about 5 times per second.
 */
void feed(const compass_math::Vec3& magUt, const compass_math::Vec3& accel);
/** The magnetometer stopped answering: no heading until the next feed(). */
void lost();
/** The corrected heading of the device (0..360, geographic north) or NaN when unknown. */
float headingDeg();

/** True while the compass needs the GPS position (mode target). */
bool wantsPosition();
/** The current position in micro-degrees (memory only, never logged or kept). */
void setPosition(int32_t latE6, int32_t lonE6);
/** No fix (anymore). */
void clearPosition();

/** Starts a calibration of `seconds` (contract range); false when the magnetometer does not work. */
bool startCalibration(int seconds);
bool calibrated();
/** The detail text of the part `compass` ("gekalibreerd" / "niet gekalibreerd"). */
const char* calibrationDetail();

/** True when the compass paints the ring (the head then leaves it alone). */
bool ownsRing();

/** target_distance_m and target_bearing_deg, only in mode target with a fix; returns how many were added. */
size_t measurements(contract::Measurement* out, size_t max);

}  // namespace compass
