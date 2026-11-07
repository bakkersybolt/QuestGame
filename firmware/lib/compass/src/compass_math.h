#pragma once

#include <stddef.h>
#include <stdint.h>

// The maths of the compass, free of Arduino code (native tests in test/test_compass/):
//   calibration   hard-iron offset and soft-iron scale per axis, from the min/max seen while turning
//   heading       tilt compensated with the accelerometer, plus the declination (geographic north)
//   alignment     the led ring against the sensor board (align_ring): the heading of led 0 at any mounting
//   geo           distance and bearing between two points in micro-degrees, GPS registers -> micro-degrees
// Axes: the body frame of the sensor board (x, y, z right-handed, z up when the board lies flat). The heading is the
// direction of +x, clockwise from north. The magnetometer must be given in the same axes as the accelerometer.
namespace compass_math {

// Declination in the Netherlands (2026): magnetic north lies about 2.5 degrees east of geographic north
constexpr float DECLINATION_DEG = 2.5f;

// Calibration is rejected when an axis spread (max - min) stays below this: the device was not turned enough.
// The field of the earth in the Netherlands is about 49 uT, so a full turn gives up to ~98 uT per axis.
constexpr float MIN_SPREAD_UT = 30.0f;
// ...or when one axis spread is more than this many times another (a magnet nearby, or only turned flat)
constexpr float MAX_SPREAD_RATIO = 2.5f;

struct Vec3 {
    float x, y, z;
};

struct Calibration {
    float offset[3];  // hard iron, uT
    float scale[3];   // soft iron (per axis), 1 = no correction
};

/** No correction: offset 0, scale 1. */
Calibration identity();
/** Applies the calibration to a raw magnetometer reading. */
Vec3 apply(const Calibration& cal, const Vec3& raw);

/** Collects the min/max per axis while the user turns the device. */
struct MinMax {
    float min[3];
    float max[3];
    uint32_t samples;
};

void reset(MinMax& mm);
void add(MinMax& mm, const Vec3& raw);

enum class CalResult { Ok, TooFewSamples, TooLittleSpread, Unbalanced };

/**
 * Turns the min/max into a calibration: offset = centre per axis, scale = mean radius / radius of the axis.
 * Anything but Ok leaves `out` untouched (the old calibration stays).
 */
CalResult finish(const MinMax& mm, Calibration& out);

/** Plausible: finite values, scales between 0.2 and 5 (e.g. after loading from NVS). */
bool valid(const Calibration& cal);

/** Wraps an angle into [0, 360). */
float wrap360(float deg);

/**
 * Magnetic heading of +x in degrees (0..360, clockwise from magnetic north), tilt compensated with the
 * accelerometer `accel` (any unit, pointing up when at rest). A zero `accel` counts as lying flat. NaN when the
 * field is zero or parallel to gravity.
 */
float magneticHeading(const Vec3& mag, const Vec3& accel);
/** Heading towards geographic north: magnetic heading + DECLINATION_DEG, wrapped. NaN stays NaN. */
float trueHeading(const Vec3& mag, const Vec3& accel);

// --- ring alignment (command align_ring) ---
//
// The ring lies across the tube of the communicator; the sensor board may sit in any position (e.g. upright in the
// tube). Aligning stores two unit vectors in the body frame of the board, measured while the tube is held upright
// with led 0 towards geographic north:
//   up     the axis of the tube, towards the head (opposite to gravity)
//   led0   the direction of led 0: geographic north, perpendicular to `up`
// The heading of led 0 is then the direction in the plane of the ring (perpendicular to `up`) whose horizontal
// part has no east component: up x east, in the ring basis (led0, up x led0). Seen from the head, up x led0 lies
// 90 degrees counterclockwise from led 0. The heading is tilt compensated with the current accelerometer reading.

/** Beyond this angle between the tube and the stored `up` the needle has no reliable direction. */
constexpr float MAX_RING_TILT_DEG = 50.0f;

struct Alignment {
    Vec3 up;    // unit vector, the axis of the tube towards the head
    Vec3 led0;  // unit vector perpendicular to `up`: where led 0 points
};

enum class AlignResult { Ok, NoGravity, NoField };

/**
 * The alignment from a (calibrated, averaged) magnetometer reading and the accelerometer while led 0 points to
 * geographic north. NoGravity: no accelerometer reading (IMU missing); NoField: the field is zero or parallel to
 * gravity. Anything but Ok leaves `out` untouched.
 */
AlignResult align(const Vec3& mag, const Vec3& accel, Alignment& out);
/** Plausible: finite unit vectors, perpendicular to each other (e.g. after loading from NVS). */
bool valid(const Alignment& alignment);
/** Angle in degrees between the stored `up` and the current accelerometer reading; NaN without a reading. */
float tiltDeg(const Alignment& alignment, const Vec3& accel);
/**
 * Magnetic heading of led 0 (0..360, clockwise from magnetic north). A zero `accel` counts as upright (the stored
 * `up`). NaN when the tube is tilted more than MAX_RING_TILT_DEG, or the field is zero or parallel to gravity.
 */
float magneticHeading(const Vec3& mag, const Vec3& accel, const Alignment& alignment);
/** Heading of led 0 towards geographic north: magnetic heading + DECLINATION_DEG, wrapped. NaN stays NaN. */
float trueHeading(const Vec3& mag, const Vec3& accel, const Alignment& alignment);

/** Distance in metres between two points in micro-degrees (equirectangular, fine within a play area). */
double distanceM(int32_t fromLatE6, int32_t fromLonE6, int32_t toLatE6, int32_t toLonE6);
/** Bearing in degrees (0..360, clockwise from north) from the first point to the second. */
float bearingDeg(int32_t fromLatE6, int32_t fromLonE6, int32_t toLatE6, int32_t toLonE6);

/**
 * A coordinate from the registers of the DFRobot GNSS (degrees, minutes, 1/100000 minutes, 'N'/'S'/'E'/'W')
 * in micro-degrees. False for impossible values (no fix yet gives zeros and no direction).
 */
bool toMicroDegrees(uint8_t degrees, uint8_t minutes, uint32_t minuteFraction, char direction, int32_t& out);

}  // namespace compass_math
