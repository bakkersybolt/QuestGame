#include "sensors.h"

#include <Adafruit_LIS3MDL.h>
#include <Adafruit_LSM6DS3TRC.h>
#include <Adafruit_MAX1704X.h>
#include <Adafruit_SHT4x.h>
#include <Arduino.h>
#include <DFRobot_GNSS.h>
#include <Wire.h>
#include <math.h>
#include <string.h>

#include "compass.h"
#include "compass_math.h"
#include "components.h"
#include "gps_test.h"
#include "nmea.h"
#include "pins.h"
#include "remote_log.h"

namespace sensors {

namespace {

using components::Id;
using components::State;

constexpr unsigned long READ_MS = 2000;     // temperature, battery, steps
constexpr unsigned long MOTION_MS = 25;     // accelerometer, gyroscope and compass: ~40 readings per second
constexpr unsigned long MOTION_REPORT_STEPS = 2000;  // log the read time once, after ~50 s
constexpr unsigned long GPS_MS = 5000;      // satellites
constexpr unsigned long GPS_TEST_MS = 1000;  // satellites during the satellite test
constexpr unsigned long GPS_COMPASS_MS = 1000;  // satellites + position while the compass points to a target
constexpr float MIN_SATS_FOR_FIX = 4;  // fewer used satellites: no position for the compass
constexpr unsigned long RETRY_MS = 10000;   // look for missing parts again

Adafruit_LSM6DS3TRC imu;
Adafruit_LIS3MDL magnetometer;
Adafruit_SHT4x climate;
Adafruit_MAX17048 battery;
DFRobot_GNSS_I2C gnss(&Wire, pins::ADDR_GPS);

bool imuOk = false, compassOk = false, climateOk = false, batteryOk = false, gpsOk = false;
float tempC = NAN, humidity = NAN, batteryPct = NAN, batteryV = NAN, gpsSats = NAN, steps = NAN;
float accelG = NAN, headingDeg = NAN;
unsigned long lastRead = 0, lastMotion = 0, lastGps = 0, lastRetry = 0;
// Time spent on the bus per motion step (logged once: the I2C bus runs at 100 kHz)
uint32_t motionSteps = 0, motionUsTotal = 0, motionUsMax = 0;
unsigned long motionSince = 0;
bool motionReported = false;

// GPS diagnosis (diag message): register reads and the NMEA sentences, without position
uint32_t gpsReads = 0, gpsReadErrors = 0;
int gpsModuleId = -1, gpsMode = -1;
char gpsUtc[9] = "", gpsDate[11] = "";

// NMEA reading, only while the diag of the GPS runs (it keeps the bus busy): ask the module to collect
// (START_GET), wait 100 ms, read the length, then read 32 bytes at a time spread over several loops.
enum class Raw { Off, Idle, Waiting, Reading };
Raw raw = Raw::Off;
constexpr unsigned long RAW_EVERY_MS = 1000;
constexpr unsigned long RAW_WAIT_MS = 100;
constexpr uint16_t RAW_MAX = 1024 + 200;  // the limit of the DFRobot library
constexpr int RAW_CHUNKS_PER_LOOP = 4;
char rawBuf[RAW_MAX + 1];
uint16_t rawLen = 0, rawPos = 0;
unsigned long rawAt = 0, rawDoneAt = 0;
uint32_t rawCycles = 0, rawEmpty = 0, rawDropped = 0;
constexpr size_t MAX_SENTENCES = 16;
char sentences[MAX_SENTENCES][nmea::MAX_SENTENCE];
size_t sentenceCount = 0;
nmea::Summary summary;

bool answers(TwoWire& bus, uint8_t address) {
    bus.beginTransmission(address);
    return bus.endTransmission() == 0;
}

/** Starts a part: no answer -> missing, answer but the driver fails -> error, else ok. */
bool start(Id id, TwoWire& bus, uint8_t address, bool (*driver)(), const char* name,
           const char* failDetail = "antwoordt, maar starten mislukt") {
    if (!answers(bus, address)) {
        char detail[64];
        snprintf(detail, sizeof(detail), "geen antwoord op 0x%02X", address);
        components::set(id, State::Missing, detail);
        return false;
    }
    if (!driver()) {
        components::set(id, State::Error, failDetail);
        return false;
    }
    components::set(id, State::Ok, name);
    return true;
}

bool startImu() {
    if (!imu.begin_I2C(pins::ADDR_IMU, &Wire)) return false;
    imu.setAccelRange(LSM6DS_ACCEL_RANGE_8_G);
    imu.setGyroRange(LSM6DS_GYRO_RANGE_500_DPS);  // a child swings fast, but rarely more than 500 degrees per second
    // 104 Hz: a fresh value for every motion step (MOTION_MS); the pedometer needs at least 26 Hz
    imu.setAccelDataRate(LSM6DS_RATE_104_HZ);
    imu.setGyroDataRate(LSM6DS_RATE_104_HZ);
    imu.enablePedometer(true);
    imu.resetPedometer();
    return true;
}

bool startCompass() {
    if (!magnetometer.begin_I2C(pins::ADDR_COMPASS, &Wire)) return false;
    magnetometer.setPerformanceMode(LIS3MDL_MEDIUMMODE);
    magnetometer.setOperationMode(LIS3MDL_CONTINUOUSMODE);
    magnetometer.setDataRate(LIS3MDL_DATARATE_80_HZ);  // a fresh value for every motion step (MOTION_MS)
    magnetometer.setRange(LIS3MDL_RANGE_4_GAUSS);
    return true;
}

bool startClimate() {
    if (!climate.begin(&Wire)) return false;
    climate.setPrecision(SHT4X_MED_PRECISION);
    climate.setHeater(SHT4X_NO_HEATER);
    return true;
}

bool startBattery() {
    return battery.begin(&Wire1);
}

bool startGps() {
    if (!gnss.begin()) return false;
    gnss.enablePower();
    gnss.setGnss(eGPS_BeiDou_GLONASS);
    return true;
}

/**
 * The OV2640 only answers on SCCB while its clock (XCLK) runs. Run it briefly, read the product id and stop it
 * again (the clock disturbs the GPS). Images are not taken yet: that is the camera driver of a later slice.
 */
void checkCamera() {
    bool axp = answers(Wire, pins::ADDR_AXP313A);
    constexpr int CHANNEL = 7;
    ledcSetup(CHANNEL, 20000000, 1);
    ledcAttachPin(pins::CAMERA_XCLK, CHANNEL);
    ledcWrite(CHANNEL, 1);
    delay(10);

    int pid = -1;
    if (answers(Wire, pins::ADDR_CAMERA)) {
        Wire.beginTransmission(pins::ADDR_CAMERA);
        Wire.write(0xFF);  // register bank select
        Wire.write(0x01);  // sensor bank
        Wire.endTransmission();
        Wire.beginTransmission(pins::ADDR_CAMERA);
        Wire.write(0x0A);  // PIDH
        if (Wire.endTransmission() == 0 && Wire.requestFrom(static_cast<int>(pins::ADDR_CAMERA), 1) == 1) {
            pid = Wire.read();
        }
    }
    ledcDetachPin(pins::CAMERA_XCLK);
    pinMode(pins::CAMERA_XCLK, INPUT);

    if (pid == 0x26) {
        components::set(Id::Camera, State::Unchecked, "OV2640 antwoordt; beeld nog niet getest");
    } else if (pid >= 0) {
        char detail[64];
        snprintf(detail, sizeof(detail), "antwoordt met onbekend id 0x%02X", pid);
        components::set(Id::Camera, State::Error, detail);
    } else if (axp) {
        components::set(Id::Camera, State::Missing, "geen antwoord; camera-voeding (AXP313A) staat nog uit");
    } else {
        components::set(Id::Camera, State::Missing, "geen antwoord op 0x30 (flex-kabel?)");
    }
}

void startMissing() {
    if (!imuOk) imuOk = start(Id::Imu, Wire, pins::ADDR_IMU, startImu, "LSM6DS3TR-C");
    if (!compassOk) compassOk = start(Id::Compass, Wire, pins::ADDR_COMPASS, startCompass,
                                       ::compass::detail());
    if (!climateOk) climateOk = start(Id::Climate, Wire, pins::ADDR_CLIMATE, startClimate, "SHT41");
    if (!gpsOk) gpsOk = start(Id::Gps, Wire, pins::ADDR_GPS, startGps, "L76K");
    if (!batteryOk) batteryOk = start(Id::Battery, Wire1, pins::ADDR_BATTERY, startBattery, "MAX17048",
                                       "antwoordt, maar niet klaar: batterij aangesloten?");
}

/** A part that stops answering gets error; startMissing() looks for it again with the missing ones. */
void lost(Id id, bool& ok, float& a, float* b = nullptr) {
    ok = false;
    a = NAN;
    if (b) *b = NAN;
    components::set(id, State::Error, "meten mislukt");
}

void readSlow() {
    if (climateOk) {
        sensors_event_t h, t;
        if (climate.getEvent(&h, &t)) {
            tempC = t.temperature;
            humidity = h.relative_humidity;
        } else {
            lost(Id::Climate, climateOk, tempC, &humidity);
        }
    }
    if (batteryOk) {
        if (answers(Wire1, pins::ADDR_BATTERY)) {
            batteryV = battery.cellVoltage();
            batteryPct = battery.cellPercent();
        } else {
            lost(Id::Battery, batteryOk, batteryV, &batteryPct);
        }
    }
    if (imuOk) {
        steps = static_cast<float>(imu.readPedometer());
    }
}

/** One motion step: accelerometer + gyroscope (one burst) and compass, fed to the compass module. */
void readMotion() {
    unsigned long started = micros();
    // Gravity for the tilt correction of the compass; zero (= lying flat) without a working IMU
    compass_math::Vec3 accel = {0, 0, 0}, gyro = {0, 0, 0};
    bool hasGyro = false;
    if (imuOk) {
        sensors_event_t a, g, t;
        if (imu.getEvent(&a, &g, &t)) {
            float m = sqrtf(a.acceleration.x * a.acceleration.x + a.acceleration.y * a.acceleration.y +
                            a.acceleration.z * a.acceleration.z);
            accelG = m / SENSORS_GRAVITY_STANDARD;
            accel = {a.acceleration.x, a.acceleration.y, a.acceleration.z};
            gyro = {g.gyro.x, g.gyro.y, g.gyro.z};  // rad/s, same axes as the accelerometer
            hasGyro = true;
        } else {
            lost(Id::Imu, imuOk, accelG, &steps);
        }
    }
    if (compassOk) {
        sensors_event_t m;
        if (magnetometer.getEvent(&m)) {
            // Calibrated, turned into the axes of the IMU, tilt compensated and filtered (compass module, lib/compass)
            ::compass::feed(compass_math::Vec3{m.magnetic.x, m.magnetic.y, m.magnetic.z}, true, accel, gyro, hasGyro);
        } else {
            ::compass::lost();
            lost(Id::Compass, compassOk, headingDeg);
        }
    } else {
        ::compass::feed(compass_math::Vec3{0, 0, 0}, false, accel, gyro, hasGyro);
    }
    headingDeg = ::compass::headingDeg();

    uint32_t took = micros() - started;
    if (motionReported) return;
    if (motionSteps == 0) motionSince = millis();
    motionSteps++;
    motionUsTotal += took;
    if (took > motionUsMax) motionUsMax = took;
    if (motionSteps >= MOTION_REPORT_STEPS) {
        motionReported = true;
        float seconds = (millis() - motionSince) / 1000.0f;
        LOGC_INFO(contract::COMPONENT_COMPASS, "Beweging: %.1f metingen/s, sensoren lezen gem. %.2f ms, max %.2f ms",
                  seconds > 0 ? (motionSteps - 1) / seconds : 0.0f, motionUsTotal / 1000.0f / motionSteps,
                  motionUsMax / 1000.0f);
    }
}

bool readGpsRegs(uint8_t reg, uint8_t* data, uint8_t len);

/**
 * The position for the compass, only while it needs one (mode target) and with enough satellites. It goes to the
 * compass module (memory only) and is never logged, sent or stored here (privacy, 08-randvoorwaarden-en-scope.md).
 */
void readPosition() {
    if (!::compass::wantsPosition()) {
        return;
    }
    if (isnan(gpsSats) || gpsSats < MIN_SATS_FOR_FIX) {
        ::compass::clearPosition();
        return;
    }
    // Registers from I2C_LAT_1 / I2C_LON_1: degrees, minutes, 3 bytes 1/100000 minutes, direction (DFRobot_GNSS)
    uint8_t b[6];
    int32_t lat = 0, lon = 0;
    bool ok = readGpsRegs(I2C_LAT_1, b, 6) &&
              compass_math::toMicroDegrees(b[0], b[1], (static_cast<uint32_t>(b[2]) << 16) | (b[3] << 8) | b[4],
                                           static_cast<char>(b[5]), lat);
    ok = ok && readGpsRegs(I2C_LON_1, b, 6) &&
         compass_math::toMicroDegrees(b[0], b[1], (static_cast<uint32_t>(b[2]) << 16) | (b[3] << 8) | b[4],
                                      static_cast<char>(b[5]), lon);
    memset(b, 0, sizeof(b));
    if (ok && !(lat == 0 && lon == 0)) {
        ::compass::setPosition(lat, lon);
    } else {
        ::compass::clearPosition();
    }
}

/** Reads registers of the GPS; false (and counted) when the module does not answer completely. */
bool readGpsRegs(uint8_t reg, uint8_t* data, uint8_t len) {
    gpsReads++;
    Wire.beginTransmission(pins::ADDR_GPS);
    Wire.write(reg);
    if (Wire.endTransmission() != 0 || Wire.requestFrom(static_cast<int>(pins::ADDR_GPS), static_cast<int>(len)) != len) {
        gpsReadErrors++;
        return false;
    }
    for (uint8_t i = 0; i < len; i++) data[i] = Wire.read();
    return true;
}

void readGps() {
    if (!gpsOk) return;
    if (!answers(Wire, pins::ADDR_GPS)) {
        lost(Id::Gps, gpsOk, gpsSats);
        return;
    }
    // The number of satellites; the position only for the compass (readPosition), never logged (privacy)
    uint8_t used = 0;
    if (readGpsRegs(I2C_USE_STAR, &used, 1)) gpsSats = used;
    readPosition();
}

/** Time, date, mode and id of the module: tells "module talks" apart from "module receives". */
void readGpsStatus() {
    uint8_t b[4];
    if (readGpsRegs(I2C_ID, b, 1)) gpsModuleId = b[0];
    if (readGpsRegs(I2C_GNSS_MODE, b, 1)) gpsMode = b[0];
    if (readGpsRegs(I2C_HOUR, b, 3)) snprintf(gpsUtc, sizeof(gpsUtc), "%02u:%02u:%02u", b[0], b[1], b[2]);
    if (readGpsRegs(I2C_YEAR_H, b, 4)) {
        snprintf(gpsDate, sizeof(gpsDate), "%04u-%02u-%02u", (static_cast<unsigned>(b[0]) << 8) | b[1], b[2], b[3]);
    }
}

void finishRaw() {
    char* lines[24];
    size_t count = nmea::splitLines(rawBuf, rawLen, lines, 24);
    nmea::Summary next;
    sentenceCount = 0;
    for (size_t i = 0; i < count; i++) {
        char clean[nmea::MAX_SENTENCE];
        if (!nmea::sanitize(lines[i], clean, sizeof(clean))) {
            rawDropped++;
            continue;
        }
        nmea::addToSummary(clean, next);
        if (sentenceCount < MAX_SENTENCES) {
            strncpy(sentences[sentenceCount], clean, nmea::MAX_SENTENCE);
            sentences[sentenceCount][nmea::MAX_SENTENCE - 1] = '\0';
            sentenceCount++;
        }
    }
    summary = next;
    // The raw text held the position: do not keep it longer than needed
    memset(rawBuf, 0, sizeof(rawBuf));
}

void maintainRaw(unsigned long now) {
    switch (raw) {
        case Raw::Off:
            return;
        case Raw::Idle: {
            if (!gpsOk || now - rawDoneAt < RAW_EVERY_MS) return;
            readGpsStatus();
            uint8_t start = 0x55;  // "collect the sentences" (DFRobot_GNSS::getGnssLen)
            Wire.beginTransmission(pins::ADDR_GPS);
            Wire.write(I2C_START_GET);
            Wire.write(start);
            if (Wire.endTransmission() != 0) {
                gpsReadErrors++;
                rawDoneAt = now;
                return;
            }
            rawAt = now;
            raw = Raw::Waiting;
            return;
        }
        case Raw::Waiting: {
            if (now - rawAt < RAW_WAIT_MS) return;
            uint8_t b[2];
            rawCycles++;
            rawDoneAt = now;
            raw = Raw::Idle;
            if (!readGpsRegs(I2C_DATA_LEN_H, b, 2)) return;
            uint16_t len = (static_cast<uint16_t>(b[0]) << 8) | b[1];
            if (len == 0 || len > RAW_MAX) {
                rawEmpty++;
                rawLen = len;
                return;
            }
            rawLen = len;
            rawPos = 0;
            raw = Raw::Reading;
            return;
        }
        case Raw::Reading: {
            for (int i = 0; i < RAW_CHUNKS_PER_LOOP && rawPos < rawLen; i++) {
                uint8_t n = static_cast<uint8_t>(rawLen - rawPos < 32 ? rawLen - rawPos : 32);
                if (!readGpsRegs(I2C_ALL_DATA, reinterpret_cast<uint8_t*>(rawBuf) + rawPos, n)) {
                    raw = Raw::Idle;
                    return;
                }
                rawPos += n;
            }
            if (rawPos >= rawLen) {
                finishRaw();
                rawDoneAt = now;
                raw = Raw::Idle;
            }
            return;
        }
    }
}

}  // namespace

void begin() {
    Wire.begin(pins::I2C_A_SDA, pins::I2C_A_SCL, pins::I2C_HZ);
    Wire1.begin(pins::I2C_B_SDA, pins::I2C_B_SCL, pins::I2C_HZ);
    startMissing();
    checkCamera();
    lastRetry = millis();
}

void maintain() {
    unsigned long now = millis();
    if (now - lastRetry >= RETRY_MS) {
        lastRetry = now;
        startMissing();
        // The camera clock (20 MHz) disturbs the GPS: no camera check during the satellite test
        if (components::state(Id::Camera) != State::Unchecked && !gps_test::active()) {
            checkCamera();
        }
    }
    if (now - lastMotion >= MOTION_MS) {
        // Keep the rhythm without catching up after a slow loop
        lastMotion = (now - lastMotion < 2 * MOTION_MS) ? lastMotion + MOTION_MS : now;
        readMotion();
    }
    if (now - lastRead >= READ_MS) {
        lastRead = now;
        readSlow();
    }
    // No other GPS registers between START_GET and the last chunk of the NMEA text
    bool rawBusy = raw == Raw::Waiting || raw == Raw::Reading;
    unsigned long gpsEvery = gps_test::active() ? GPS_TEST_MS : (::compass::wantsPosition() ? GPS_COMPASS_MS : GPS_MS);
    if (!rawBusy && now - lastGps >= gpsEvery) {
        lastGps = now;
        readGps();
    }
    maintainRaw(now);
}

void setGpsRaw(bool on) {
    if (on && raw == Raw::Off) {
        raw = Raw::Idle;
        rawDoneAt = millis() - RAW_EVERY_MS;
        sentenceCount = 0;
        summary = nmea::Summary();
    } else if (!on) {
        raw = Raw::Off;
        memset(rawBuf, 0, sizeof(rawBuf));
    }
}

size_t gpsDiag(contract::DiagField* out, size_t max, const char** lines, size_t& lineCount, size_t maxLines) {
    contract::DiagField fields[] = {
        {"started", gpsOk ? 1.0 : 0.0, nullptr},
        {"i2c_answers", answers(Wire, pins::ADDR_GPS) ? 1.0 : 0.0, nullptr},
        {"module_id", gpsModuleId < 0 ? NAN : static_cast<double>(gpsModuleId), nullptr},
        {"sats_used", gpsSats, nullptr},
        {"gnss_mode", gpsMode < 0 ? NAN : static_cast<double>(gpsMode), nullptr},
        {"utc", 0, gpsUtc[0] ? gpsUtc : nullptr},
        {"date", 0, gpsDate[0] ? gpsDate : nullptr},
        {"reads", static_cast<double>(gpsReads), nullptr},
        {"read_errors", static_cast<double>(gpsReadErrors), nullptr},
        {"nmea_cycles", static_cast<double>(rawCycles), nullptr},
        {"nmea_empty", static_cast<double>(rawEmpty), nullptr},
        {"nmea_bytes", static_cast<double>(rawLen), nullptr},
        {"nmea_dropped", static_cast<double>(rawDropped), nullptr},
        {"sats_in_view", summary.satsInView < 0 ? NAN : static_cast<double>(summary.satsInView), nullptr},
        {"max_snr", summary.maxSnr < 0 ? NAN : static_cast<double>(summary.maxSnr), nullptr},
        {"fix_quality", summary.fixQuality < 0 ? NAN : static_cast<double>(summary.fixQuality), nullptr},
        {"fix_mode", summary.fixMode < 0 ? NAN : static_cast<double>(summary.fixMode), nullptr},
        {"hdop", summary.hdop < 0 ? NAN : static_cast<double>(summary.hdop), nullptr},
        {"nmea_utc", 0, summary.utc[0] ? summary.utc : nullptr},
        {"test_running", gps_test::active() ? 1.0 : 0.0, nullptr},
    };
    size_t n = 0;
    for (const auto& field : fields) {
        if (n < max) out[n++] = field;
    }
    lineCount = 0;
    for (size_t i = 0; i < sentenceCount && lineCount < maxLines; i++) lines[lineCount++] = sentences[i];
    return n;
}

size_t measurements(contract::Measurement* out, size_t max) {
    const contract::Measurement items[] = {
        {contract::MEASURE_TEMP_C, tempC},         {contract::MEASURE_HUMIDITY, humidity},
        {contract::MEASURE_BATTERY_PCT, batteryPct}, {contract::MEASURE_BATTERY_V, batteryV},
        {contract::MEASURE_GPS_SATS, gpsSats},     {contract::MEASURE_STEPS, steps},
        {contract::MEASURE_ACCEL_G, accelG},       {contract::MEASURE_HEADING_DEG, headingDeg},
    };
    size_t n = 0;
    for (const auto& item : items) {
        if (n < max) out[n++] = item;
    }
    n += ::compass::measurements(out + n, max - n);  // distance/bearing to the target, never the position
    return n;
}

bool readStepCounter(uint16_t& total) {
    if (!imuOk) {
        return false;
    }
    total = imu.readPedometer();
    steps = static_cast<float>(total);
    return true;
}

float temperatureC() {
    return tempC;
}

float humidityPct() {
    return humidity;
}

float batteryPercent() {
    return batteryPct;
}

int gpsSatellites() {
    return gpsOk && !isnan(gpsSats) ? static_cast<int>(gpsSats) : 0;
}

bool gpsWorking() {
    return gpsOk;
}

size_t liveMeasurements(contract::Measurement* out, size_t max) {
    size_t n = 0;
    if (n < max) out[n++] = {contract::MEASURE_ACCEL_G, accelG};
    if (n < max) out[n++] = {contract::MEASURE_HEADING_DEG, headingDeg};
    n += ::compass::diagnosis(out + n, max - n);  // raw field, acceleration and tilt: only live
    n += ::compass::measurements(out + n, max - n);
    return n;
}

}  // namespace sensors
