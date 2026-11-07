#include "compass_math.h"

#include <math.h>

namespace compass_math {

namespace {

constexpr double EARTH_RADIUS_M = 6371000.0;
constexpr double PI_D = 3.14159265358979323846;
constexpr float RAD_TO_DEG_F = 57.29577951308232f;

Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

float length(const Vec3& v) {
    return sqrtf(v.x * v.x + v.y * v.y + v.z * v.z);
}

float dot(const Vec3& a, const Vec3& b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

Vec3 scaled(const Vec3& v, float f) {
    return {v.x * f, v.y * f, v.z * f};
}

Vec3 sum(const Vec3& a, const Vec3& b) {
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}

bool finite(const Vec3& v) {
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.z);
}

}  // namespace

Calibration identity() {
    return {{0, 0, 0}, {1, 1, 1}};
}

Vec3 apply(const Calibration& cal, const Vec3& raw) {
    return {(raw.x - cal.offset[0]) * cal.scale[0], (raw.y - cal.offset[1]) * cal.scale[1],
            (raw.z - cal.offset[2]) * cal.scale[2]};
}

void reset(MinMax& mm) {
    for (int i = 0; i < 3; i++) {
        mm.min[i] = INFINITY;
        mm.max[i] = -INFINITY;
    }
    mm.samples = 0;
}

void add(MinMax& mm, const Vec3& raw) {
    const float v[3] = {raw.x, raw.y, raw.z};
    for (int i = 0; i < 3; i++) {
        if (!isfinite(v[i])) return;
    }
    for (int i = 0; i < 3; i++) {
        if (v[i] < mm.min[i]) mm.min[i] = v[i];
        if (v[i] > mm.max[i]) mm.max[i] = v[i];
    }
    mm.samples++;
}

CalResult finish(const MinMax& mm, Calibration& out) {
    if (mm.samples < 10) return CalResult::TooFewSamples;
    float radius[3];
    float smallest = INFINITY, largest = 0;
    for (int i = 0; i < 3; i++) {
        float spread = mm.max[i] - mm.min[i];
        if (!(spread >= MIN_SPREAD_UT)) return CalResult::TooLittleSpread;
        radius[i] = spread / 2.0f;
        if (radius[i] < smallest) smallest = radius[i];
        if (radius[i] > largest) largest = radius[i];
    }
    if (largest > smallest * MAX_SPREAD_RATIO) return CalResult::Unbalanced;
    float mean = (radius[0] + radius[1] + radius[2]) / 3.0f;
    for (int i = 0; i < 3; i++) {
        out.offset[i] = (mm.max[i] + mm.min[i]) / 2.0f;
        out.scale[i] = mean / radius[i];
    }
    return CalResult::Ok;
}

bool valid(const Calibration& cal) {
    for (int i = 0; i < 3; i++) {
        if (!isfinite(cal.offset[i]) || !isfinite(cal.scale[i])) return false;
        if (cal.scale[i] < 0.2f || cal.scale[i] > 5.0f) return false;
    }
    return true;
}

bool valid(const AxisMap& map) {
    return axesHandedness(map.axis[0], map.axis[1], map.axis[2]) == 1;
}

Vec3 remap(const AxisMap& map, const Vec3& v) {
    const float in[3] = {v.x, v.y, v.z};
    float out[3];
    for (int i = 0; i < 3; i++) {
        int index = axisIndex(map.axis[i]);
        out[i] = index < 0 ? NAN : axisSign(map.axis[i]) * in[index];
    }
    return {out[0], out[1], out[2]};
}

float wrap180(float deg) {
    if (!isfinite(deg)) return deg;
    float w = wrap360(deg + 180.0f) - 180.0f;
    return w;
}

float wrap360(float deg) {
    if (!isfinite(deg)) return deg;
    float w = fmodf(deg, 360.0f);
    if (w < 0) w += 360.0f;
    if (w >= 360.0f) w -= 360.0f;  // fmodf of e.g. -1e-6 + 360 rounds to 360
    return w;
}

float magneticHeading(const Vec3& mag, const Vec3& accel) {
    Vec3 up = accel;
    if (length(up) < 1e-6f) up = {0, 0, 1};
    // East = field x up (perpendicular to gravity and to the field), north = up x east: both horizontal
    Vec3 east = cross(mag, up);
    float el = length(east);
    if (!(el > 1e-9f)) return NAN;
    Vec3 north = cross(up, east);
    float nl = length(north);
    if (!(nl > 1e-9f)) return NAN;
    // Heading of +x: the angle of the x axis between north and east
    float h = atan2f(east.x / el, north.x / nl) * RAD_TO_DEG_F;
    return wrap360(h);
}

float trueHeading(const Vec3& mag, const Vec3& accel) {
    float h = magneticHeading(mag, accel);
    return isnan(h) ? h : wrap360(h + DECLINATION_DEG);
}

AlignResult align(const Vec3& mag, const Vec3& accel, Alignment& out) {
    float al = length(accel);
    if (!(al > 1e-6f) || !finite(accel)) return AlignResult::NoGravity;
    Vec3 up = scaled(accel, 1.0f / al);
    Vec3 east = cross(mag, up);
    float el = length(east);
    if (!(el > 1e-9f)) return AlignResult::NoField;
    east = scaled(east, 1.0f / el);
    Vec3 north = cross(up, east);  // magnetic north, horizontal, unit
    // Geographic north lies DECLINATION_DEG west (counterclockwise seen from above) of magnetic north
    float d = DECLINATION_DEG / RAD_TO_DEG_F;
    Vec3 led0 = sum(scaled(north, cosf(d)), scaled(east, -sinf(d)));
    out.up = up;
    out.led0 = scaled(led0, 1.0f / length(led0));
    return AlignResult::Ok;
}

bool valid(const Alignment& alignment) {
    if (!finite(alignment.up) || !finite(alignment.led0)) return false;
    if (fabsf(length(alignment.up) - 1.0f) > 0.01f || fabsf(length(alignment.led0) - 1.0f) > 0.01f) return false;
    return fabsf(dot(alignment.up, alignment.led0)) < 0.01f;
}

float tiltDeg(const Alignment& alignment, const Vec3& accel) {
    float al = length(accel);
    if (!(al > 1e-6f)) return NAN;
    float c = dot(alignment.up, accel) / al;
    if (c > 1.0f) c = 1.0f;
    if (c < -1.0f) c = -1.0f;
    return acosf(c) * RAD_TO_DEG_F;
}

float magneticHeading(const Vec3& mag, const Vec3& accel, const Alignment& alignment) {
    Vec3 up = alignment.up;
    float al = length(accel);
    if (al > 1e-6f) {
        if (!(tiltDeg(alignment, accel) <= MAX_RING_TILT_DEG)) return NAN;
        up = scaled(accel, 1.0f / al);
    }
    Vec3 east = cross(mag, up);  // horizontal, towards magnetic east
    float el = length(east);
    if (!(el > 1e-9f)) return NAN;
    // The ring basis: e0 = led 0, e1 = 90 degrees counterclockwise seen from the head. The north-pointing direction
    // in the ring plane is up x east = (-east.e1, east.e0); led 0 lies that angle clockwise from north.
    Vec3 e1 = cross(alignment.up, alignment.led0);
    float east0 = dot(east, alignment.led0);
    float east1 = dot(east, e1);
    if (!(fabsf(east0) + fabsf(east1) > 1e-9f)) return NAN;
    return wrap360(atan2f(east0, -east1) * RAD_TO_DEG_F);
}

float trueHeading(const Vec3& mag, const Vec3& accel, const Alignment& alignment) {
    float h = magneticHeading(mag, accel, alignment);
    return isnan(h) ? h : wrap360(h + DECLINATION_DEG);
}

namespace {
void delta(int32_t fromLatE6, int32_t fromLonE6, int32_t toLatE6, int32_t toLonE6, double& north, double& east) {
    double lat1 = fromLatE6 / 1e6 * PI_D / 180.0;
    double lat2 = toLatE6 / 1e6 * PI_D / 180.0;
    double dLon = static_cast<double>(static_cast<int64_t>(toLonE6) - fromLonE6) / 1e6 * PI_D / 180.0;
    if (dLon > PI_D) dLon -= 2 * PI_D;
    if (dLon < -PI_D) dLon += 2 * PI_D;
    north = (lat2 - lat1) * EARTH_RADIUS_M;
    east = dLon * cos((lat1 + lat2) / 2.0) * EARTH_RADIUS_M;
}
}  // namespace

double distanceM(int32_t fromLatE6, int32_t fromLonE6, int32_t toLatE6, int32_t toLonE6) {
    double north, east;
    delta(fromLatE6, fromLonE6, toLatE6, toLonE6, north, east);
    return sqrt(north * north + east * east);
}

float bearingDeg(int32_t fromLatE6, int32_t fromLonE6, int32_t toLatE6, int32_t toLonE6) {
    double north, east;
    delta(fromLatE6, fromLonE6, toLatE6, toLonE6, north, east);
    if (north == 0 && east == 0) return 0;
    return wrap360(static_cast<float>(atan2(east, north) * 180.0 / PI_D));
}

bool toMicroDegrees(uint8_t degrees, uint8_t minutes, uint32_t minuteFraction, char direction, int32_t& out) {
    bool lat = direction == 'N' || direction == 'S';
    bool lon = direction == 'E' || direction == 'W';
    if (!lat && !lon) return false;
    if (minutes >= 60 || minuteFraction >= 100000) return false;
    if ((lat && degrees > 90) || (lon && degrees > 180)) return false;
    // degrees + (minutes + fraction / 100000) / 60, in micro-degrees: (minutes * 100000 + fraction) / 6
    int64_t value = static_cast<int64_t>(degrees) * 1000000 +
                    (static_cast<int64_t>(minutes) * 100000 + minuteFraction + 3) / 6;
    if (direction == 'S' || direction == 'W') value = -value;
    out = static_cast<int32_t>(value);
    return true;
}

}  // namespace compass_math
