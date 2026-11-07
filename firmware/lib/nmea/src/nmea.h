#pragma once

#include <stddef.h>

// NMEA sentences of the GPS without position, for the diag message (privacy: aansluitschema.md §5).
// Free of Arduino code: `pio test -e native` tests it (test/test_nmea/).
//
// Only these sentences pass, with their checksum recomputed:
//   GGA  time, fix quality, satellites used, HDOP   (latitude, longitude, altitude and geoid removed)
//   RMC  time, status, date                         (latitude, longitude, speed, course and variation removed)
//   GLL  time, status                               (latitude and longitude removed)
//   GSA  fix mode, satellite ids, DOP               (no position in it)
//   GSV  satellites in view: id, elevation, azimuth, signal/noise (no position of the receiver)
//   TXT, ZDA  text of the module, date and time
// Everything else (VTG speed, proprietary sentences, garbage) is dropped.
namespace nmea {

constexpr size_t MAX_SENTENCE = 83;  // 82 characters plus the terminator (NMEA 0183)

/**
 * Splits `buf` in place on line ends and NUL bytes; returns the number of non-empty lines put in `lines`.
 * `buf` must have room for len + 1 bytes (a terminator is written at buf[len]).
 */
size_t splitLines(char* buf, size_t len, char** lines, size_t maxLines);

/** Writes `in` without position to `out`; false when the sentence must not leave the device. */
bool sanitize(const char* in, char* out, size_t outSize);

/** What the sentences say about the reception (filled from sanitized sentences). -1 = not seen. */
struct Summary {
    int satsInView = -1;   // sum of GSV "in view" over the systems (GPS, BeiDou, GLONASS, ...)
    int maxSnr = -1;       // strongest signal/noise ratio in dB-Hz over all satellites in view
    int fixQuality = -1;   // GGA: 0 none, 1 GPS, 2 DGPS, ...
    int fixMode = -1;      // GSA: 1 none, 2 2D, 3 3D
    float hdop = -1;       // GGA
    char utc[9] = "";      // GGA/RMC time as hh:mm:ss
};

/** Adds one sanitized sentence to the summary. */
void addToSummary(const char* sentence, Summary& summary);

}  // namespace nmea
