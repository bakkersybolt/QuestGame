// Native tests of the compass maths and the compass on the led ring: `pio test -e native`.
#include <math.h>
#include <unity.h>

#include "compass_math.h"
#include "compass_ring.h"

using compass_math::Vec3;
using compass_ring::Layout;
using compass_ring::LEDS;
using compass_ring::Mode;
using compass_ring::View;

void setUp() {}
void tearDown() {}

namespace {

constexpr float DEG = 3.14159265f / 180.0f;
const Layout STRAIGHT = {0.0f, true};  // led 0 on +x, numbered clockwise

// The field of the earth in the Netherlands: ~49 uT, inclination ~67 degrees (pointing north and down)
constexpr float FIELD_UT = 49.0f;
constexpr float INCLINATION_DEG = 67.0f;

float dot(const Vec3& a, const Vec3& b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

Vec3 cross(const Vec3& a, const Vec3& b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

/** Rotates v around the unit axis k by `deg` (Rodrigues). */
Vec3 rotate(const Vec3& v, const Vec3& k, float deg) {
    float c = cosf(deg * DEG), s = sinf(deg * DEG);
    Vec3 kxv = cross(k, v);
    float kv = dot(k, v);
    return {v.x * c + kxv.x * s + k.x * kv * (1 - c), v.y * c + kxv.y * s + k.y * kv * (1 - c),
            v.z * c + kxv.z * s + k.z * kv * (1 - c)};
}

// Azimuth of +x (its horizontal projection) after the last reading(): what a perfect compass shows
float lastAzimuth = 0;

/**
 * What the sensors read (body frame) when +x points to `headingDeg` (clockwise from magnetic north) and the board
 * is then tilted by `rollDeg` around its x axis and `pitchDeg` around its y axis. World frame: east, north, up.
 */
void reading(float headingDeg, float rollDeg, float pitchDeg, Vec3& mag, Vec3& accel) {
    Vec3 x = {sinf(headingDeg * DEG), cosf(headingDeg * DEG), 0};
    Vec3 z = {0, 0, 1};
    Vec3 y = cross(z, x);
    y = rotate(y, x, rollDeg);
    z = rotate(z, x, rollDeg);
    x = rotate(x, y, pitchDeg);
    z = rotate(z, y, pitchDeg);
    const Vec3 field = {0, FIELD_UT * cosf(INCLINATION_DEG * DEG), -FIELD_UT * sinf(INCLINATION_DEG * DEG)};
    const Vec3 up = {0, 0, 9.81f};  // the accelerometer reads the reaction to gravity: up
    mag = {dot(field, x), dot(field, y), dot(field, z)};
    accel = {dot(up, x), dot(up, y), dot(up, z)};
    lastAzimuth = compass_math::wrap360(atan2f(x.x, x.y) / DEG);
}

float angleDiff(float a, float b) {
    float d = fmodf(a - b + 540.0f, 360.0f) - 180.0f;
    return fabsf(d);
}

int brightest(const compass_ring::Rgb* leds) {
    int best = 0, bestSum = -1;
    for (int i = 0; i < LEDS; i++) {
        int sum = leds[i].r + leds[i].g + leds[i].b;
        if (sum > bestSum) {
            bestSum = sum;
            best = i;
        }
    }
    return best;
}

int litCount(const compass_ring::Rgb* leds) {
    int n = 0;
    for (int i = 0; i < LEDS; i++) n += leds[i] != compass_ring::OFF;
    return n;
}

}  // namespace

// --- heading ---

static void test_flat_heading_follows_the_x_axis() {
    const float headings[] = {0, 45, 90, 180, 270, 300};
    for (float h : headings) {
        Vec3 m, a;
        reading(h, 0, 0, m, a);
        TEST_ASSERT_FLOAT_WITHIN(0.1f, 0.0f, angleDiff(compass_math::magneticHeading(m, a), h));
    }
}

static void test_tilting_20_degrees_changes_heading_less_than_3() {
    const float headings[] = {0, 90, 135, 200, 315};
    const float tilts[][2] = {{20, 0}, {-20, 0}, {0, 20}, {0, -20}, {14, 14}};
    float naiveWorst = 0;
    for (float h : headings) {
        Vec3 flatM, flatA;
        reading(h, 0, 0, flatM, flatA);
        float flat = compass_math::magneticHeading(flatM, flatA);
        for (const auto& t : tilts) {
            Vec3 m, a;
            reading(h, t[0], t[1], m, a);
            float tilted = compass_math::magneticHeading(m, a);
            // Tilting 20 degrees around one axis: the heading stays within 3 degrees of the flat one
            if (t[0] == 0 || t[1] == 0) TEST_ASSERT_LESS_THAN_FLOAT(3.0f, angleDiff(tilted, flat));
            // Around both axes +x itself turns a little (~3.5 deg): the heading follows the real direction of +x
            TEST_ASSERT_LESS_THAN_FLOAT(0.5f, angleDiff(tilted, lastAzimuth));
            // Without tilt compensation (only the flat projection) the error is large at this inclination
            float noTilt = compass_math::magneticHeading(m, Vec3{0, 0, 1});
            float err = angleDiff(noTilt, h);
            if (err > naiveWorst) naiveWorst = err;
        }
    }
    TEST_ASSERT_GREATER_THAN_FLOAT(10.0f, naiveWorst);  // the test would catch a missing tilt correction
}

static void test_zero_accel_counts_as_flat() {
    Vec3 m, a;
    reading(90, 0, 0, m, a);
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 90.0f, compass_math::magneticHeading(m, Vec3{0, 0, 0}));
}

static void test_no_field_gives_nan() {
    TEST_ASSERT_TRUE(isnan(compass_math::magneticHeading(Vec3{0, 0, 0}, Vec3{0, 0, 9.81f})));
    TEST_ASSERT_TRUE(isnan(compass_math::trueHeading(Vec3{0, 0, -40}, Vec3{0, 0, 9.81f})));
}

static void test_true_heading_adds_declination() {
    Vec3 m, a;
    reading(359, 0, 0, m, a);
    // 359 + 2.5 wraps to 1.5
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 1.5f, compass_math::trueHeading(m, a));
    reading(100, 0, 0, m, a);
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 102.5f, compass_math::trueHeading(m, a));
}

static void test_wrap360() {
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 1.0f, compass_math::wrap360(361.0f));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 359.0f, compass_math::wrap360(-1.0f));
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.0f, compass_math::wrap360(720.0f));
    float w = compass_math::wrap360(-1e-7f);
    TEST_ASSERT_TRUE(w >= 0.0f && w < 360.0f);
}

// --- calibration ---

static void test_calibration_from_min_max() {
    // A distorted field: offset (10, -20, 5) uT and radii 50, 40, 45 per axis
    compass_math::MinMax mm;
    compass_math::reset(mm);
    const float off[3] = {10, -20, 5}, rad[3] = {50, 40, 45};
    for (int i = 0; i < 360; i += 10) {
        for (int j = -80; j <= 80; j += 20) {
            float u = cosf(j * DEG) * cosf(i * DEG), v = cosf(j * DEG) * sinf(i * DEG), w = sinf(j * DEG);
            compass_math::add(mm, Vec3{off[0] + rad[0] * u, off[1] + rad[1] * v, off[2] + rad[2] * w});
        }
    }
    compass_math::add(mm, Vec3{off[0], off[1], off[2] + rad[2]});
    compass_math::add(mm, Vec3{off[0], off[1], off[2] - rad[2]});
    compass_math::Calibration cal = compass_math::identity();
    TEST_ASSERT_TRUE(compass_math::finish(mm, cal) == compass_math::CalResult::Ok);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 10.0f, cal.offset[0]);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, -20.0f, cal.offset[1]);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 5.0f, cal.offset[2]);
    // After the correction every axis has the same radius (the mean, 45)
    Vec3 px = compass_math::apply(cal, Vec3{off[0] + rad[0], off[1], off[2]});
    Vec3 py = compass_math::apply(cal, Vec3{off[0], off[1] + rad[1], off[2]});
    Vec3 pz = compass_math::apply(cal, Vec3{off[0], off[1], off[2] + rad[2]});
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 45.0f, px.x);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 45.0f, py.y);
    TEST_ASSERT_FLOAT_WITHIN(0.5f, 45.0f, pz.z);
    TEST_ASSERT_TRUE(compass_math::valid(cal));
}

static void test_calibration_rejected_without_turning() {
    compass_math::Calibration cal = compass_math::identity();
    cal.offset[0] = 7;  // the old calibration must stay
    compass_math::MinMax mm;
    compass_math::reset(mm);
    // Lying still: hardly any spread
    for (int i = 0; i < 100; i++) compass_math::add(mm, Vec3{20.0f + (i % 3), -5.0f, -40.0f});
    TEST_ASSERT_TRUE(compass_math::finish(mm, cal) == compass_math::CalResult::TooLittleSpread);
    TEST_ASSERT_EQUAL_FLOAT(7.0f, cal.offset[0]);

    // Only turned flat on the table: x and y spread, z does not
    compass_math::reset(mm);
    for (int i = 0; i < 360; i += 5) {
        compass_math::add(mm, Vec3{19.0f * cosf(i * DEG), 19.0f * sinf(i * DEG), -45.0f});
    }
    TEST_ASSERT_TRUE(compass_math::finish(mm, cal) == compass_math::CalResult::TooLittleSpread);

    // Too few samples
    compass_math::reset(mm);
    compass_math::add(mm, Vec3{-50, -50, -50});
    compass_math::add(mm, Vec3{50, 50, 50});
    TEST_ASSERT_TRUE(compass_math::finish(mm, cal) == compass_math::CalResult::TooFewSamples);
    TEST_ASSERT_EQUAL_FLOAT(7.0f, cal.offset[0]);
}

static void test_calibration_rejected_when_unbalanced() {
    compass_math::Calibration cal = compass_math::identity();
    compass_math::MinMax mm;
    compass_math::reset(mm);
    for (int i = 0; i < 20; i++) {
        float s = (i % 2) ? 1.0f : -1.0f;
        compass_math::add(mm, Vec3{s * 200.0f, s * 20.0f, s * 25.0f});
    }
    TEST_ASSERT_TRUE(compass_math::finish(mm, cal) == compass_math::CalResult::Unbalanced);
}

static void test_calibration_validity() {
    compass_math::Calibration cal = compass_math::identity();
    TEST_ASSERT_TRUE(compass_math::valid(cal));
    cal.scale[1] = 0.0f;
    TEST_ASSERT_FALSE(compass_math::valid(cal));
    cal = compass_math::identity();
    cal.offset[2] = NAN;
    TEST_ASSERT_FALSE(compass_math::valid(cal));
}

// --- geo ---

static void test_distance_and_bearing_between_known_points() {
    // Expected values from a haversine calculation in Python (math module, R = 6371000 m):
    //   (52.090000, 5.120000) -> (52.090900, 5.121500): 143.238 m, initial bearing 45.680 deg
    //   (52.090900, 5.121500) -> (52.090000, 5.120000): 143.238 m, 225.681 deg
    //   (52.0, 5.0) -> (52.0, 5.001): 68.458 m, 90.000 deg;  (52.0, 5.0) -> (52.001, 5.0): 111.195 m, 0.000 deg
    TEST_ASSERT_FLOAT_WITHIN(0.5, 143.238, compass_math::distanceM(52090000, 5120000, 52090900, 5121500));
    TEST_ASSERT_FLOAT_WITHIN(0.2f, 45.680f, compass_math::bearingDeg(52090000, 5120000, 52090900, 5121500));
    TEST_ASSERT_FLOAT_WITHIN(0.5, 143.238, compass_math::distanceM(52090900, 5121500, 52090000, 5120000));
    TEST_ASSERT_FLOAT_WITHIN(0.2f, 225.681f, compass_math::bearingDeg(52090900, 5121500, 52090000, 5120000));
    TEST_ASSERT_FLOAT_WITHIN(0.2, 68.458, compass_math::distanceM(52000000, 5000000, 52000000, 5001000));
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 90.0f, compass_math::bearingDeg(52000000, 5000000, 52000000, 5001000));
    TEST_ASSERT_FLOAT_WITHIN(0.2, 111.195, compass_math::distanceM(52000000, 5000000, 52001000, 5000000));
    TEST_ASSERT_FLOAT_WITHIN(0.1f, 0.0f, compass_math::bearingDeg(52000000, 5000000, 52001000, 5000000));
    TEST_ASSERT_FLOAT_WITHIN(0.01, 0.0, compass_math::distanceM(52000000, 5000000, 52000000, 5000000));
}

static void test_gps_registers_to_micro_degrees() {
    int32_t v = 0;
    // 52 deg 05.40000 min N = 52.090000
    TEST_ASSERT_TRUE(compass_math::toMicroDegrees(52, 5, 40000, 'N', v));
    TEST_ASSERT_EQUAL_INT32(52090000, v);
    // 5 deg 07.20000 min E = 5.120000; W and S are negative
    TEST_ASSERT_TRUE(compass_math::toMicroDegrees(5, 7, 20000, 'E', v));
    TEST_ASSERT_EQUAL_INT32(5120000, v);
    TEST_ASSERT_TRUE(compass_math::toMicroDegrees(5, 7, 20000, 'W', v));
    TEST_ASSERT_EQUAL_INT32(-5120000, v);
    // Without a fix the module gives no direction; impossible values are refused
    TEST_ASSERT_FALSE(compass_math::toMicroDegrees(0, 0, 0, '\0', v));
    TEST_ASSERT_FALSE(compass_math::toMicroDegrees(52, 60, 0, 'N', v));
    TEST_ASSERT_FALSE(compass_math::toMicroDegrees(91, 0, 0, 'N', v));
    TEST_ASSERT_FALSE(compass_math::toMicroDegrees(5, 0, 100000, 'E', v));
}

// --- ring ---

static void test_north_at_heading_0_90_180_270() {
    compass_ring::Rgb leds[LEDS];
    // +x points north: north is straight ahead, led 0
    compass_ring::north(0, STRAIGHT, leds);
    TEST_ASSERT_EQUAL(0, brightest(leds));
    TEST_ASSERT_EQUAL(1, litCount(leds));
    TEST_ASSERT_TRUE(leds[0] == compass_ring::ICE_BLUE);
    // +x points east: north is 90 degrees to the left = 270 clockwise = led 6
    compass_ring::north(90, STRAIGHT, leds);
    TEST_ASSERT_EQUAL(6, brightest(leds));
    TEST_ASSERT_EQUAL(1, litCount(leds));
    compass_ring::north(180, STRAIGHT, leds);
    TEST_ASSERT_EQUAL(4, brightest(leds));
    compass_ring::north(270, STRAIGHT, leds);
    TEST_ASSERT_EQUAL(2, brightest(leds));
}

static void test_layout_parameters() {
    compass_ring::Rgb leds[LEDS];
    // Leds numbered counter-clockwise: north at 270 clockwise = 90 counter-clockwise = led 2
    compass_ring::north(90, Layout{0.0f, false}, leds);
    TEST_ASSERT_EQUAL(2, brightest(leds));
    // Led 0 sits at 90 degrees (on +y side, clockwise numbering): straight ahead is then led 6
    compass_ring::north(0, Layout{90.0f, true}, leds);
    TEST_ASSERT_EQUAL(6, brightest(leds));
}

static void test_interpolation_at_22_5_degrees() {
    float w[LEDS];
    compass_ring::needleWeights(22.5f, STRAIGHT, w);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.5f, w[0]);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.5f, w[1]);
    for (int i = 2; i < LEDS; i++) TEST_ASSERT_EQUAL_FLOAT(0.0f, w[i]);
    compass_ring::Rgb leds[LEDS];
    compass_ring::needle(22.5f, compass_ring::GOLD, STRAIGHT, leds);
    TEST_ASSERT_TRUE(leds[0] == leds[1]);
    TEST_ASSERT_EQUAL_UINT8(128, leds[0].r);  // half of 255, rounded
    // A quarter of the way: 75 % on led 0
    compass_ring::needleWeights(11.25f, STRAIGHT, w);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.75f, w[0]);
    TEST_ASSERT_FLOAT_WITHIN(1e-4f, 0.25f, w[1]);
}

static void test_wrap_around_359_to_1() {
    float a[LEDS], b[LEDS];
    compass_ring::needleWeights(359.0f, STRAIGHT, a);
    compass_ring::needleWeights(1.0f, STRAIGHT, b);
    // Both mostly on led 0, the rest on the neighbour at the other side; nothing jumps across the ring
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 44.0f / 45.0f, a[0]);
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1.0f / 45.0f, a[7]);
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 44.0f / 45.0f, b[0]);
    TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1.0f / 45.0f, b[1]);
    // Target bearing 1 with heading 359: 2 degrees to the right
    compass_ring::Rgb leds[LEDS];
    compass_ring::target(359.0f, 1.0f, STRAIGHT, leds);
    TEST_ASSERT_EQUAL(0, brightest(leds));
    TEST_ASSERT_TRUE(leds[1] != compass_ring::OFF);
    TEST_ASSERT_TRUE(leds[7] == compass_ring::OFF);
}

static void test_target_is_gold_and_relative_to_heading() {
    compass_ring::Rgb leds[LEDS];
    // Heading 90 (east), target in the south (180): 90 degrees to the right = led 2
    compass_ring::target(90.0f, 180.0f, STRAIGHT, leds);
    TEST_ASSERT_EQUAL(2, brightest(leds));
    TEST_ASSERT_TRUE(leds[2] == compass_ring::GOLD);
}

static void test_searching_runs_around_faintly() {
    compass_ring::Rgb leds[LEDS];
    compass_ring::searching(0, compass_ring::FAINT_GOLD, leds);
    TEST_ASSERT_EQUAL(1, litCount(leds));
    TEST_ASSERT_TRUE(leds[0] == compass_ring::FAINT_GOLD);
    compass_ring::searching(compass_ring::SEARCH_STEP_MS * 3, compass_ring::FAINT_GOLD, leds);
    TEST_ASSERT_TRUE(leds[3] == compass_ring::FAINT_GOLD);
    compass_ring::searching(compass_ring::SEARCH_STEP_MS * 9, compass_ring::FAINT_GOLD, leds);
    TEST_ASSERT_TRUE(leds[1] == compass_ring::FAINT_GOLD);
    TEST_ASSERT_TRUE(compass_ring::FAINT_GOLD.r < compass_ring::GOLD.r / 4);
}

static void test_arrived_pulses_green() {
    compass_ring::Rgb low[LEDS], high[LEDS];
    compass_ring::arrived(0, low);
    compass_ring::arrived(compass_ring::ARRIVED_PERIOD_MS / 2, high);
    TEST_ASSERT_EQUAL(LEDS, litCount(low));
    for (int i = 0; i < LEDS; i++) {
        TEST_ASSERT_EQUAL_UINT8(0, high[i].r);
        TEST_ASSERT_TRUE(high[i] == compass_ring::GREEN);
        TEST_ASSERT_TRUE(low[i].g < high[i].g / 4);
    }
}

static void test_calibrating_fills_up() {
    compass_ring::Rgb leds[LEDS];
    compass_ring::calibrating(0.0f, 0, leds);
    TEST_ASSERT_EQUAL(1, litCount(leds));  // the first led blinks
    compass_ring::calibrating(0.5f, 250, leds);
    TEST_ASSERT_EQUAL(4, litCount(leds));
    compass_ring::calibrating(1.0f, 0, leds);
    TEST_ASSERT_EQUAL(LEDS, litCount(leds));
}

static void test_choose_order() {
    compass_ring::State s = {Mode::Target, false, false, true, true, 50.0, 10};
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::Target);
    s.distanceM = 9.0;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::Arrived);
    s.headingKnown = false;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::Arrived);
    s.distanceM = 50.0;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::Searching);
    s.headingKnown = true;
    s.fix = false;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::Searching);
    // unlinked wins over the compass, a calibration wins over unlinked
    s.unlinked = true;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::None);
    s.calibrating = true;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::Calibrating);
    // north needs no fix; off leaves the ring to the head
    s = {Mode::North, false, false, true, false, 0.0, 0};
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::North);
    s.headingKnown = false;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::Searching);
    s.mode = Mode::Off;
    TEST_ASSERT_TRUE(compass_ring::choose(s) == View::None);
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_flat_heading_follows_the_x_axis);
    RUN_TEST(test_tilting_20_degrees_changes_heading_less_than_3);
    RUN_TEST(test_zero_accel_counts_as_flat);
    RUN_TEST(test_no_field_gives_nan);
    RUN_TEST(test_true_heading_adds_declination);
    RUN_TEST(test_wrap360);
    RUN_TEST(test_calibration_from_min_max);
    RUN_TEST(test_calibration_rejected_without_turning);
    RUN_TEST(test_calibration_rejected_when_unbalanced);
    RUN_TEST(test_calibration_validity);
    RUN_TEST(test_distance_and_bearing_between_known_points);
    RUN_TEST(test_gps_registers_to_micro_degrees);
    RUN_TEST(test_north_at_heading_0_90_180_270);
    RUN_TEST(test_layout_parameters);
    RUN_TEST(test_interpolation_at_22_5_degrees);
    RUN_TEST(test_wrap_around_359_to_1);
    RUN_TEST(test_target_is_gold_and_relative_to_heading);
    RUN_TEST(test_searching_runs_around_faintly);
    RUN_TEST(test_arrived_pulses_green);
    RUN_TEST(test_calibrating_fills_up);
    RUN_TEST(test_choose_order);
    return UNITY_END();
}
