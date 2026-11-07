#include "compass_filter.h"

#include <math.h>

namespace compass_filter {

namespace {

constexpr float RAD_TO_DEG_F = 57.29577951308232f;

float length(const Vec3& v) {
    return sqrtf(v.x * v.x + v.y * v.y + v.z * v.z);
}

float dot(const Vec3& a, const Vec3& b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

Vec3 sub(const Vec3& a, const Vec3& b) {
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}

Vec3 add(const Vec3& a, const Vec3& b) {
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}

Vec3 scaled(const Vec3& v, float f) {
    return {v.x * f, v.y * f, v.z * f};
}

bool finite(const Vec3& v) {
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.z);
}

float clampf(float v, float low, float high) {
    return v < low ? low : (v > high ? high : v);
}

}  // namespace

Estimator::Estimator() {
    reset();
}

void Estimator::reset() {
    gravity_ = {0, 0, 0};
    gravityKnown_ = false;
    bias_ = {0, 0, 0};
    stillAccel_ = {0, 0, 0};
    stillMag_ = {0, 0, 0};
    stillFor_ = 0;
    heading_ = 0;
    headingKnown_ = false;
    sinceMeasured_ = 0;
    measured_ = NAN;
}

void Estimator::updateGravity(const Reading& reading, float dt) {
    float al = length(reading.accel);
    if (!(al > 1e-3f) || !finite(reading.accel)) {
        gravityKnown_ = false;  // no accelerometer: the heading counts the board as flat / upright
        return;
    }
    if (!gravityKnown_) {
        gravity_ = reading.accel;
        gravityKnown_ = true;
        return;
    }
    if (reading.hasGyro && finite(reading.gyro)) {
        // A direction fixed in the world, seen from the turning board: dg/dt = -w x g
        Vec3 w = sub(reading.gyro, bias_);
        gravity_ = sub(gravity_, scaled(cross(w, gravity_), dt));
    }
    float off = fabsf(al / STANDARD_GRAVITY - 1.0f);
    float weight = clampf(1.0f - off / GRAVITY_TRUST_G, GRAVITY_MIN_WEIGHT, 1.0f);
    float k = weight * dt / (GRAVITY_TAU_S + dt);
    gravity_ = add(gravity_, scaled(sub(reading.accel, gravity_), k));
}

void Estimator::updateBias(const Reading& reading, float dt) {
    if (!reading.hasGyro || !reading.hasMag || !finite(reading.gyro) || !finite(reading.mag) ||
        !(length(reading.accel) > 1e-3f)) {
        stillFor_ = 0;
        return;
    }
    bool still = stillFor_ > 0 && length(sub(reading.accel, stillAccel_)) < STILL_ACCEL &&
                 length(sub(reading.mag, stillMag_)) < STILL_FIELD_UT;
    if (!still) {
        // A new window starts here
        stillAccel_ = reading.accel;
        stillMag_ = reading.mag;
        stillFor_ = dt > 0 ? dt : 1e-3f;
        return;
    }
    stillFor_ += dt;
    if (stillFor_ < STILL_S || length(reading.gyro) > MAX_BIAS_RAD_S) {
        return;
    }
    float k = dt / (BIAS_TAU_S + dt);
    bias_ = add(bias_, scaled(sub(reading.gyro, bias_), k));
}

float Estimator::update(const Reading& reading, float dtS, const Alignment* alignment) {
    float dt = isfinite(dtS) ? clampf(dtS, 0.0f, MAX_STEP_S) : 0.0f;
    updateBias(reading, dt);
    updateGravity(reading, dt);

    Vec3 up = gravity();  // zero without an accelerometer: flat (or the aligned "up")
    measured_ = NAN;
    if (reading.hasMag && finite(reading.mag)) {
        measured_ = alignment ? compass_math::trueHeading(reading.mag, up, *alignment)
                              : compass_math::trueHeading(reading.mag, up);
    }

    // Turn rate around "up": turning counterclockwise seen from above (positive around up) lowers the heading
    bool gyro = reading.hasGyro && gravityKnown_ && finite(reading.gyro);
    if (headingKnown_ && gyro) {
        float rate = -dot(sub(reading.gyro, bias_), scaled(gravity_, 1.0f / length(gravity_))) * RAD_TO_DEG_F;
        heading_ = compass_math::wrap360(heading_ + rate * dt);
    }

    if (isnan(measured_)) {
        sinceMeasured_ += dt;
        if (sinceMeasured_ > HOLD_S) headingKnown_ = false;
        return heading();
    }
    sinceMeasured_ = 0;
    if (!headingKnown_) {
        heading_ = measured_;
        headingKnown_ = true;
        return heading();
    }
    float error = compass_math::wrap180(measured_ - heading_);
    float step = error * dt / ((gyro ? HEADING_TAU_S : HEADING_TAU_NO_GYRO_S) + dt);
    if (gyro) {
        float most = MAX_CORRECTION_DEG_S * dt;
        step = clampf(step, -most, most);
    }
    heading_ = compass_math::wrap360(heading_ + step);
    return heading();
}

float Estimator::heading() const {
    return headingKnown_ ? heading_ : NAN;
}

float Estimator::tiltDeg(const Alignment* alignment) const {
    if (!gravityKnown_) return NAN;
    if (alignment) return compass_math::tiltDeg(*alignment, gravity_);
    float gl = length(gravity_);
    return acosf(clampf(gravity_.z / gl, -1.0f, 1.0f)) * RAD_TO_DEG_F;
}

}  // namespace compass_filter
