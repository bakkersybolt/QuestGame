#pragma once

#include <stddef.h>

#include "messages.h"

// The I2C sensors (aansluitschema.md §2): IMU with step counter, compass, temperature/humidity, GPS (bus A) and
// the battery meter (bus B), plus a check whether the camera answers on SCCB. Each part sets its state in
// `components`; a part that is missing is looked for again every 10 s, so plugging it in later works.
// Reading is short (a few ms per sensor) and paced in maintain(): no blocking waits.
// Compass: the raw magnetometer and accelerometer go to `compass` (calibration, tilt correction, declination);
// heading_deg is the corrected heading. In compass mode target the GPS position is read every second and handed
// to `compass` only (memory only): it is never logged, sent or stored.
namespace sensors {

void begin();
void maintain();
/** Adds the last values (NaN when unknown) to `out`; returns the number added (at most `max`). */
size_t measurements(contract::Measurement* out, size_t max);
/**
 * Reads the cumulative step counter of the IMU now (one short I2C read, for the log once per second); false
 * without a working IMU. The counter is 16 bits and wraps (activity::stepsBetween).
 */
bool readStepCounter(uint16_t& total);
/** The last readings (every 2 s); NaN when unknown. */
float temperatureC();
float humidityPct();
float batteryPercent();
/** Used satellites of the last reading; 0 while searching or when the GPS does not work. */
int gpsSatellites();
bool gpsWorking();
/** Reads the NMEA sentences of the GPS (about once per second) while on: only during its diag. */
void setGpsRaw(bool on);
/**
 * Diagnosis of the GPS for the diag message: the fields go into `out` (returns how many), the last NMEA
 * sentences, already without position, into `lines`. The pointers stay valid until the next maintain().
 */
size_t gpsDiag(contract::DiagField* out, size_t max, const char** lines, size_t& lineCount, size_t maxLines);
/**
 * The values that change quickly (accel_g, heading_deg, and in compass mode target with a fix target_distance_m
 * and target_bearing_deg), for the live stream.
 */
size_t liveMeasurements(contract::Measurement* out, size_t max);

}  // namespace sensors
