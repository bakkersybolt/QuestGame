#pragma once

#include "compass_math.h"

// The steady heading of the communicator, free of Arduino code (native tests in test/test_compass/). One step per
// reading of the sensors (~40 Hz):
//   gravity   the accelerometer smoothed (tau GRAVITY_TAU_S), turned along with the gyroscope between readings and
//             trusted less while |a| is far from 1 g (shaking, swinging)
//   heading   tilt compensated with that gravity (compass_math), then a complementary filter: the gyroscope (turn
//             rate around "up") predicts, the compass corrects slowly (tau HEADING_TAU_S), across 359 -> 0
//   hold      without a compass heading (tilted too far, no reading) the last heading is kept for HOLD_S
//   bias      the zero-rate offset of the gyroscope, learnt while the device lies still
// Without a gyroscope the heading follows the compass like firmware 0.6.1 (tau HEADING_TAU_NO_GYRO_S).
namespace compass_filter {

using compass_math::Alignment;
using compass_math::Vec3;

constexpr float STANDARD_GRAVITY = 9.80665f;  // m/s2
constexpr float GRAVITY_TAU_S = 0.3f;
// Weight of the accelerometer: 1 at |a| = 1 g, down to GRAVITY_MIN_WEIGHT at |a| = 1 g +- GRAVITY_TRUST_G
constexpr float GRAVITY_TRUST_G = 0.25f;
constexpr float GRAVITY_MIN_WEIGHT = 0.05f;
constexpr float HEADING_TAU_S = 1.0f;
constexpr float HEADING_TAU_NO_GYRO_S = 0.2f;  // 0.6.1: half of each new reading at 5 readings per second
// With the gyroscope the compass pulls at most this fast: one wild compass reading cannot throw the needle
constexpr float MAX_CORRECTION_DEG_S = 45.0f;
constexpr float HOLD_S = 1.0f;
// Learning the gyro offset: still = accelerometer and field stay within these bounds for STILL_S
constexpr float STILL_S = 1.0f;
constexpr float STILL_ACCEL = 0.3f;     // m/s2
constexpr float STILL_FIELD_UT = 2.0f;  // ~6 degrees of turning in the field of the Netherlands
constexpr float BIAS_TAU_S = 2.0f;
constexpr float MAX_BIAS_RAD_S = 0.35f;  // ~20 degrees per second: anything above is turning, not an offset
constexpr float MAX_STEP_S = 0.2f;       // a longer gap between readings counts as this

struct Reading {
    Vec3 accel;    // m/s2, pointing up at rest (Adafruit_LSM6DS); zero = no accelerometer
    Vec3 gyro;     // rad/s, right-handed, same axes as accel; only with hasGyro
    bool hasGyro;
    Vec3 mag;      // uT, calibrated and in the axes of the accelerometer; hasMag false = no reading
    bool hasMag;
};

class Estimator {
public:
    Estimator();
    void reset();
    /** Forgets the heading only (e.g. after a new alignment); gravity and the gyro offset stay. */
    void forgetHeading() { headingKnown_ = false; }
    /**
     * One step `dtS` seconds after the previous one. `alignment` (may be null): the heading of led 0 in the plane of
     * the ring (align_ring), else of +x of a flat board. Returns heading().
     */
    float update(const Reading& reading, float dtS, const Alignment* alignment);
    /** The filtered heading towards geographic north (0..360), NaN when unknown. */
    float heading() const;
    /** The heading of the compass alone in the last step (NaN when it had none): for tests and diagnosis. */
    float measured() const { return measured_; }
    /** The smoothed gravity (m/s2, pointing up), zero when unknown. */
    Vec3 gravity() const { return gravityKnown_ ? gravity_ : Vec3{0, 0, 0}; }
    /** Angle between the smoothed gravity and "up" (the aligned axis, else +z); NaN without gravity. */
    float tiltDeg(const Alignment* alignment) const;
    /** The learnt zero-rate offset of the gyroscope, rad/s. */
    Vec3 gyroBias() const { return bias_; }

private:
    void updateGravity(const Reading& reading, float dt);
    void updateBias(const Reading& reading, float dt);

    Vec3 gravity_;
    bool gravityKnown_;
    Vec3 bias_;
    Vec3 stillAccel_, stillMag_;
    float stillFor_;
    float heading_;
    bool headingKnown_;
    float sinceMeasured_;
    float measured_;
};

}  // namespace compass_filter
