#include "sensors.h"

#include <Adafruit_LIS3MDL.h>
#include <Adafruit_LSM6DS3TRC.h>
#include <Adafruit_MAX1704X.h>
#include <Adafruit_SHT4x.h>
#include <Arduino.h>
#include <DFRobot_GNSS.h>
#include <Wire.h>
#include <math.h>

#include "components.h"
#include "gps_test.h"
#include "pins.h"
#include "remote_log.h"

namespace sensors {

namespace {

using components::Id;
using components::State;

constexpr unsigned long READ_MS = 2000;     // temperature, battery, steps
constexpr unsigned long FAST_MS = 200;      // acceleration and heading (live)
constexpr unsigned long GPS_MS = 5000;      // satellites
constexpr unsigned long GPS_TEST_MS = 1000;  // satellites during the satellite test
constexpr unsigned long RETRY_MS = 10000;   // look for missing parts again

Adafruit_LSM6DS3TRC imu;
Adafruit_LIS3MDL compass;
Adafruit_SHT4x climate;
Adafruit_MAX17048 battery;
DFRobot_GNSS_I2C gnss(&Wire, pins::ADDR_GPS);

bool imuOk = false, compassOk = false, climateOk = false, batteryOk = false, gpsOk = false;
float tempC = NAN, humidity = NAN, batteryPct = NAN, batteryV = NAN, gpsSats = NAN, steps = NAN;
float accelG = NAN, headingDeg = NAN;
unsigned long lastRead = 0, lastFast = 0, lastGps = 0, lastRetry = 0;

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
    imu.setAccelDataRate(LSM6DS_RATE_52_HZ);
    imu.setGyroDataRate(LSM6DS_RATE_52_HZ);
    imu.enablePedometer(true);
    imu.resetPedometer();
    return true;
}

bool startCompass() {
    if (!compass.begin_I2C(pins::ADDR_COMPASS, &Wire)) return false;
    compass.setPerformanceMode(LIS3MDL_MEDIUMMODE);
    compass.setOperationMode(LIS3MDL_CONTINUOUSMODE);
    compass.setDataRate(LIS3MDL_DATARATE_10_HZ);
    compass.setRange(LIS3MDL_RANGE_4_GAUSS);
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
    if (!compassOk) compassOk = start(Id::Compass, Wire, pins::ADDR_COMPASS, startCompass, "LIS3MDL");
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

void readFast() {
    if (imuOk) {
        sensors_event_t a, g, t;
        if (imu.getEvent(&a, &g, &t)) {
            float m = sqrtf(a.acceleration.x * a.acceleration.x + a.acceleration.y * a.acceleration.y +
                            a.acceleration.z * a.acceleration.z);
            accelG = m / SENSORS_GRAVITY_STANDARD;
        } else {
            lost(Id::Imu, imuOk, accelG, &steps);
        }
    }
    if (compassOk) {
        sensors_event_t m;
        if (compass.getEvent(&m)) {
            float heading = atan2f(m.magnetic.y, m.magnetic.x) * 180.0f / static_cast<float>(M_PI);
            headingDeg = heading < 0 ? heading + 360.0f : heading;
        } else {
            lost(Id::Compass, compassOk, headingDeg);
        }
    }
}

void readGps() {
    if (!gpsOk) return;
    if (!answers(Wire, pins::ADDR_GPS)) {
        lost(Id::Gps, gpsOk, gpsSats);
        return;
    }
    // Only the number of satellites: never the position (privacy, aansluitschema.md §5)
    gpsSats = gnss.getNumSatUsed();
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
    if (now - lastFast >= FAST_MS) {
        lastFast = now;
        readFast();
    }
    if (now - lastRead >= READ_MS) {
        lastRead = now;
        readSlow();
    }
    if (now - lastGps >= (gps_test::active() ? GPS_TEST_MS : GPS_MS)) {
        lastGps = now;
        readGps();
    }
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
    return n;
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
    return n;
}

}  // namespace sensors
