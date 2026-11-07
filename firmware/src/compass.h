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
// tilt compensated (lib/compass) with the calibration from `calibrate_compass` (also in NVS). After `align_ring`
// (also in NVS) the heading is that of led 0 in the plane of the ring, whatever way the board sits in the tube;
// without it the heading of +x of a flat board with RING_LED0_DEG. The ring order is
// tests > calibration > alignment > signal > unlinked (head) > compass > head; the head asks ownsRing() before
// it paints.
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
 * One reading of the sensors (~40 per second, sensors.cpp): the magnetometer raw in its own axes (uT; hasMag false
 * without a reading), the accelerometer (m/s2, pointing up at rest; zero vector when the IMU is missing) and the
 * gyroscope (rad/s, same axes; hasGyro false without). The calibration works in the axes of the LIS3MDL, then
 * pins::MAG_AXES turns the field into those of the accelerometer; lib/compass/compass_filter smooths the heading.
 */
void feed(const compass_math::Vec3& magUt, bool hasMag, const compass_math::Vec3& accel,
          const compass_math::Vec3& gyro, bool hasGyro);
/** The magnetometer stopped answering: the filter starts afresh. */
void lost();
/**
 * The filtered heading of the device (0..360, geographic north): of led 0 after align_ring, else of +x. NaN when
 * unknown, also once the tube is tilted more than compass_math::MAX_RING_TILT_DEG from the aligned "up" for longer
 * than compass_filter::HOLD_S.
 */
float headingDeg();
/**
 * The diagnosis for the live stream: mag_x/y/z_ut (calibrated, own axes of the LIS3MDL), acc_x/y/z (m/s2) and
 * tilt_deg (smoothed gravity against the aligned "up"); returns how many were added (NaN = left out).
 */
size_t diagnosis(contract::Measurement* out, size_t max);

/** True while the compass needs the GPS position (mode target). */
bool wantsPosition();
/** The current position in micro-degrees (memory only, never logged or kept). */
void setPosition(int32_t latE6, int32_t lonE6);
/** No fix (anymore). */
void clearPosition();

/** Starts a calibration of `seconds` (contract range); false when the magnetometer does not work. */
bool startCalibration(int seconds);
bool calibrated();
/** True while a calibration runs (it comes before a signal on the ring). */
bool calibrating();

/** align_ring start: led 0 burns until confirm/cancel or 120 s; false when the magnetometer does not work. */
bool startAlignment();
enum class ConfirmResult { Ok, NotStarted, Unavailable };
/**
 * align_ring confirm: the mean of the last readings (~1 s) becomes the alignment (NVS). NotStarted without a
 * start; Unavailable without fresh readings, without an accelerometer or with a useless field (alignment stays on).
 */
ConfirmResult confirmAlignment();
/** align_ring cancel: false when no alignment was running. */
bool cancelAlignment();
bool aligned();
/** True between align_ring start and confirm/cancel or the timeout of 120 s (it comes before a signal). */
bool aligning();

/**
 * The detail text of the part `compass`: "niet gekalibreerd", "gekalibreerd, niet uitgelijnd", "gekalibreerd en
 * uitgelijnd" or "uitgelijnd, niet gekalibreerd".
 */
const char* detail();

/** True when the compass paints the ring (the head then leaves it alone). */
bool ownsRing();

/** target_distance_m and target_bearing_deg, only in mode target with a fix; returns how many were added. */
size_t measurements(contract::Measurement* out, size_t max);

}  // namespace compass
