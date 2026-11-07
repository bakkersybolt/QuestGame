#include "compass.h"

#include <Arduino.h>
#include <math.h>
#include <string.h>

#include "compass_ring.h"
#include "components.h"
#include "config_store.h"
#include "head.h"
#include "led_ring.h"
#include "pins.h"
#include "remote_log.h"

namespace compass {

namespace {

constexpr unsigned long FRAME_MS = 20;
constexpr unsigned long POSITION_MAX_AGE_MS = 15000;  // a fix older than this counts as no fix
constexpr unsigned long HEADING_MAX_AGE_MS = 2000;    // no reading for this long: heading unknown
constexpr float SMOOTHING = 0.5f;                     // share of a new reading in the heading (5 readings/s)
constexpr const char* DETAIL_CALIBRATED = "gekalibreerd";
constexpr const char* DETAIL_NOT_CALIBRATED = "niet gekalibreerd";

const compass_ring::Layout LAYOUT = {pins::RING_LED0_DEG, pins::RING_CLOCKWISE};

contract::CompassMessage current = {};
compass_ring::Mode mode = compass_ring::Mode::Off;

compass_math::Calibration calibration = compass_math::identity();
bool isCalibrated = false;

// Heading as a smoothed unit vector (averaging angles directly breaks at 359 -> 0)
float headingSin = 0, headingCos = 0;
bool headingValid = false;
unsigned long headingAt = 0;

// Position: memory only (privacy), never logged, sent or stored
bool hasFix = false;
int32_t posLatE6 = 0, posLonE6 = 0;
unsigned long positionAt = 0;

// Calibration in steps on millis(): feed() collects, maintain() finishes
bool calibrating = false;
unsigned long calStartedAt = 0, calDurationMs = 0;
compass_math::MinMax minMax;

unsigned long lastFrame = 0;
unsigned long viewSince = 0;
compass_ring::View shownView = compass_ring::View::None;
compass_ring::Rgb shown[compass_ring::LEDS];
bool repaint = true;

compass_ring::Mode toMode(const char* value) {
    if (strcmp(value, contract::COMPASS_MODE_NORTH) == 0) return compass_ring::Mode::North;
    if (strcmp(value, contract::COMPASS_MODE_TARGET) == 0) return compass_ring::Mode::Target;
    return compass_ring::Mode::Off;
}

bool same(const contract::CompassMessage& a, const contract::CompassMessage& b) {
    return strcmp(a.mode, b.mode) == 0 && a.latE6 == b.latE6 && a.lonE6 == b.lonE6 && a.radiusM == b.radiusM;
}

void apply(const contract::CompassMessage& message) {
    current = message;
    mode = toMode(message.mode);
    repaint = true;
}

void describe(const char* prefix) {
    // Never the coordinates in a log line: only the mode and the radius
    if (mode == compass_ring::Mode::Target) {
        LOGC_INFO(contract::COMPONENT_COMPASS, "%s: doel, straal %d m", prefix, current.radiusM);
    } else {
        LOGC_INFO(contract::COMPONENT_COMPASS, "%s: %s", prefix, current.mode);
    }
}

bool headingKnown(unsigned long now) {
    return headingValid && now - headingAt < HEADING_MAX_AGE_MS;
}

bool fix(unsigned long now) {
    return hasFix && now - positionAt < POSITION_MAX_AGE_MS;
}

void finishCalibration() {
    calibrating = false;
    repaint = true;
    compass_math::Calibration next = calibration;
    compass_math::CalResult result = compass_math::finish(minMax, next);
    float spread[3];
    for (int i = 0; i < 3; i++) {
        spread[i] = minMax.samples ? minMax.max[i] - minMax.min[i] : 0.0f;
    }
    if (result != compass_math::CalResult::Ok) {
        const char* why = result == compass_math::CalResult::TooFewSamples     ? "te weinig metingen"
                          : result == compass_math::CalResult::TooLittleSpread ? "te weinig gedraaid"
                                                                               : "ongelijke spreiding (magneet in de buurt?)";
        LOGC_WARN(contract::COMPONENT_COMPASS,
                  "Kalibratie verworpen: %s (spreiding x %.0f, y %.0f, z %.0f uT, %lu metingen); %s blijft", why,
                  spread[0], spread[1], spread[2], static_cast<unsigned long>(minMax.samples),
                  isCalibrated ? "de vorige kalibratie" : "zonder kalibratie");
        return;
    }
    calibration = next;
    isCalibrated = true;
    if (!config_store::saveCompassCalibration(calibration)) {
        LOGC_WARN(contract::COMPONENT_COMPASS, "Kalibratie niet bewaard in NVS");
    }
    LOGC_INFO(contract::COMPONENT_COMPASS,
              "Kompas gekalibreerd: offset %.1f/%.1f/%.1f uT, schaal %.2f/%.2f/%.2f (%lu metingen)",
              calibration.offset[0], calibration.offset[1], calibration.offset[2], calibration.scale[0],
              calibration.scale[1], calibration.scale[2], static_cast<unsigned long>(minMax.samples));
    if (components::state(components::Id::Compass) == components::State::Ok) {
        components::set(components::Id::Compass, components::State::Ok, DETAIL_CALIBRATED);
    }
}

void paint(unsigned long now) {
    compass_ring::State state;
    state.mode = mode;
    state.calibrating = calibrating;
    state.unlinked = head::mode() == head::Mode::Unlinked;
    state.headingKnown = headingKnown(now);
    state.fix = fix(now);
    state.distanceM = state.fix && mode == compass_ring::Mode::Target
                          ? compass_math::distanceM(posLatE6, posLonE6, current.latE6, current.lonE6)
                          : 0.0;
    state.radiusM = current.radiusM;
    compass_ring::View view = compass_ring::choose(state);
    if (view != shownView) {
        shownView = view;
        viewSince = now;
        repaint = true;
    }
    if (view == compass_ring::View::None) {
        return;  // the head has the ring
    }
    if (led_ring::busy()) {
        repaint = true;  // a test owns the ring; paint again once it is done
        return;
    }
    compass_ring::Rgb next[compass_ring::LEDS];
    unsigned long ms = now - viewSince;
    float heading = headingDeg();
    switch (view) {
        case compass_ring::View::Calibrating:
            compass_ring::calibrating(static_cast<float>(now - calStartedAt) / calDurationMs, ms, next);
            break;
        case compass_ring::View::North:
            compass_ring::north(heading, LAYOUT, next);
            break;
        case compass_ring::View::Target:
            compass_ring::target(heading,
                                 compass_math::bearingDeg(posLatE6, posLonE6, current.latE6, current.lonE6), LAYOUT,
                                 next);
            break;
        case compass_ring::View::Arrived:
            compass_ring::arrived(ms, next);
            break;
        case compass_ring::View::Searching:
            compass_ring::searching(
                ms, mode == compass_ring::Mode::North ? compass_ring::FAINT_ICE_BLUE : compass_ring::FAINT_GOLD, next);
            break;
        case compass_ring::View::None:
            return;
    }
    bool unchanged = !repaint;
    for (int i = 0; unchanged && i < compass_ring::LEDS; i++) {
        unchanged = next[i] == shown[i];
    }
    if (unchanged) {
        return;
    }
    if (led_ring::paintCompass(next)) {
        memcpy(shown, next, sizeof(shown));
        repaint = false;
    }
}

}  // namespace

void begin() {
    compass_math::Calibration stored;
    if (config_store::loadCompassCalibration(stored) && compass_math::valid(stored)) {
        calibration = stored;
        isCalibrated = true;
    }
    char json[128];
    contract::CompassMessage message = {};
    if (config_store::loadCompass(json, sizeof(json)) &&
        contract::parseCompass(json, strlen(json), message) == contract::ParseResult::Ok) {
        apply(message);
        describe("Kompas bij opstarten");
    } else {
        strncpy(current.mode, contract::COMPASS_MODE_OFF, sizeof(current.mode) - 1);
        mode = compass_ring::Mode::Off;
        LOGC_INFO(contract::COMPONENT_COMPASS, "Kompas bij opstarten: off (niets bewaard)");
    }
    LOGC_INFO(contract::COMPONENT_COMPASS, "Kompas %s", calibrationDetail());
}

void maintain() {
    unsigned long now = millis();
    if (calibrating && now - calStartedAt >= calDurationMs) {
        finishCalibration();
    }
    if (!repaint && now - lastFrame < FRAME_MS) {
        return;
    }
    lastFrame = now;
    paint(now);
}

void onMessage(const contract::CompassMessage& message) {
    if (same(message, current)) {
        return;  // the retained message after a reconnect: nothing changed, nothing written
    }
    apply(message);
    describe("Kompas");
    char json[128];
    if (!contract::buildCompass(json, sizeof(json), message) || !config_store::saveCompass(json)) {
        LOGC_WARN(contract::COMPONENT_COMPASS, "Kompasbericht niet bewaard in NVS");
    }
}

void feed(const compass_math::Vec3& magUt, const compass_math::Vec3& accel) {
    compass_math::Vec3 mag = {magUt.x * pins::MAG_SIGN_X, magUt.y * pins::MAG_SIGN_Y, magUt.z * pins::MAG_SIGN_Z};
    if (calibrating) {
        compass_math::add(minMax, mag);
    }
    float h = compass_math::trueHeading(compass_math::apply(calibration, mag), accel);
    if (isnan(h)) {
        return;
    }
    float rad = h * static_cast<float>(M_PI) / 180.0f;
    unsigned long now = millis();
    if (!headingKnown(now)) {
        headingSin = sinf(rad);
        headingCos = cosf(rad);
    } else {
        headingSin += SMOOTHING * (sinf(rad) - headingSin);
        headingCos += SMOOTHING * (cosf(rad) - headingCos);
    }
    headingValid = true;
    headingAt = now;
}

void lost() {
    headingValid = false;
}

float headingDeg() {
    if (!headingKnown(millis())) {
        return NAN;
    }
    return compass_math::wrap360(atan2f(headingSin, headingCos) * 180.0f / static_cast<float>(M_PI));
}

bool wantsPosition() {
    return mode == compass_ring::Mode::Target;
}

void setPosition(int32_t latE6, int32_t lonE6) {
    posLatE6 = latE6;
    posLonE6 = lonE6;
    positionAt = millis();
    hasFix = true;
}

void clearPosition() {
    hasFix = false;
    posLatE6 = 0;
    posLonE6 = 0;
}

bool startCalibration(int seconds) {
    if (components::state(components::Id::Compass) != components::State::Ok) {
        return false;
    }
    if (seconds < contract::CALIBRATE_COMPASS_SECONDS_MIN) seconds = contract::CALIBRATE_COMPASS_SECONDS_MIN;
    if (seconds > contract::CALIBRATE_COMPASS_SECONDS_MAX) seconds = contract::CALIBRATE_COMPASS_SECONDS_MAX;
    compass_math::reset(minMax);
    calStartedAt = millis();
    calDurationMs = static_cast<unsigned long>(seconds) * 1000UL;
    calibrating = true;
    repaint = true;
    LOGC_INFO(contract::COMPONENT_COMPASS, "Kalibratie gestart: %d s rondjes en achtjes draaien", seconds);
    return true;
}

bool calibrated() {
    return isCalibrated;
}

const char* calibrationDetail() {
    return isCalibrated ? DETAIL_CALIBRATED : DETAIL_NOT_CALIBRATED;
}

bool ownsRing() {
    return shownView != compass_ring::View::None;
}

size_t measurements(contract::Measurement* out, size_t max) {
    size_t n = 0;
    if (mode != compass_ring::Mode::Target || !fix(millis())) {
        return n;
    }
    double distance = compass_math::distanceM(posLatE6, posLonE6, current.latE6, current.lonE6);
    float bearing = compass_math::bearingDeg(posLatE6, posLonE6, current.latE6, current.lonE6);
    if (n < max) out[n++] = {contract::MEASURE_TARGET_DISTANCE_M, static_cast<double>(lround(distance))};
    if (n < max) out[n++] = {contract::MEASURE_TARGET_BEARING_DEG, round(bearing * 10.0) / 10.0};
    return n;
}

}  // namespace compass
