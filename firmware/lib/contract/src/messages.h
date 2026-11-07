#pragma once

#include <stddef.h>
#include <stdint.h>

#include "contract.h"

// Builds and parses the messages of the contract. Free of Arduino code, so `pio test -e native` tests it
// on the laptop (test/test_contract/). Every function writes into a buffer of the caller: no heap use.

namespace contract {

/** "devices/<deviceId>/<kind>"; false when the buffer is too small. */
bool buildTopic(char* buf, size_t size, const char* deviceId, const char* kind);

/** One measurement in a telemetry message, e.g. {"heap", 182340}. */
struct Measurement {
    const char* key;
    double value;
};

// The build functions return the length of the JSON, or 0 when the buffer is too small.
size_t buildTelemetry(char* buf, size_t size, uint32_t uptimeMs, const Measurement* items, size_t count);
size_t buildStatus(char* buf, size_t size, const char* state);
/**
 * Room for one live message (live_stream.cpp): at most LIVE_MAX_ITEMS measurements in a buffer of LIVE_PAYLOAD_SIZE.
 * A full message (all live keys, long values) fits; checked natively in test/test_contract/.
 */
constexpr size_t LIVE_MAX_ITEMS = 20;
constexpr size_t LIVE_PAYLOAD_SIZE = 768;
/** Live measurements during `live` (same shape as telemetry, other topic; never stored by the backend). */
size_t buildLive(char* buf, size_t size, uint32_t uptimeMs, const Measurement* items, size_t count);
/** The state of one part in a components message, e.g. {"camera", "error", "geen antwoord"}. */
struct ComponentStatus {
    const char* id;     // one of the COMPONENT_* ids
    const char* state;  // one of the COMP_STATE_* states
    const char* detail;  // optional explanation (the cause with missing/error): nullptr or "" leaves it out
};

size_t buildComponents(char* buf, size_t size, const ComponentStatus* items, size_t count);
/** Telemetry with measurements and booleans (button_pressed); a NaN value is left out. */
struct Flag {
    const char* key;
    bool value;
};
size_t buildTelemetryWithFlags(char* buf, size_t size, uint32_t uptimeMs, const Measurement* items, size_t count,
                               const Flag* flags, size_t flagCount);
/** `ip` and `resetReason` (one of the RESET_* codes) are optional: nullptr or "" leaves them out. */
size_t buildInfo(char* buf, size_t size, const char* firmware, const char* board, const char* ip = nullptr,
                 const char* resetReason = nullptr);
/** `component` (one of the COMPONENT_* ids) is optional: nullptr or "" leaves it out. */
size_t buildLog(char* buf, size_t size, LogLevel level, const char* msg, const char* component = nullptr);

/** One value in a diag message: text when `text` is set, otherwise the number (NaN is left out). */
struct DiagField {
    const char* key;
    double number;
    const char* text;
};
/**
 * A diag message about one part. `listKey` with `lines` adds a list of text (e.g. the NMEA sentences of the
 * GPS, already without position); nullptr or 0 lines leaves it out.
 */
size_t buildDiag(char* buf, size_t size, const char* component, uint32_t uptimeMs, const DiagField* fields,
                 size_t count, const char* listKey = nullptr, const char* const* lines = nullptr,
                 size_t lineCount = 0);
size_t buildAck(char* buf, size_t size, const char* commandId, bool ok, const char* error);

/** A command from the backend. Arguments get a field per command (blink, live; ping has none). */
struct Command {
    char id[40];
    char name[24];
    int blinkTimes;
    int liveSeconds;  // 0 = stop
    int liveRateHz;
    int testSeconds;  // test_led_ring, test_speaker
    int testMinutes;  // test_gps (0 = stop)
    char diagComponent[16];  // diag: one of the DIAG_COMPONENT_* ids
    int diagSeconds;         // diag (0 = stop)
    char phrase[32];         // play_phrase: one of the PHRASE_* keys
    int calibrateSeconds;    // calibrate_compass
    char alignStep[8];       // align_ring: one of the ALIGN_RING_STEP_*
};

enum class ParseResult { Ok, InvalidJson, UnsupportedVersion, UnknownCommand, InvalidArgs };

/** Parses a cmd message. With an error, `out.id` is still filled when the message had one (for the ack). */
ParseResult parseCommand(const char* json, size_t len, Command& out);

/** True for one of the MODE_* values. */
bool isMode(const char* value);
/** True for one of the PHRASE_* keys. */
bool isPhrase(const char* key);

/**
 * Parses a message on the topic `mode` into `out` (one of the MODE_*). InvalidArgs for an unknown mode; `out`
 * is then empty.
 */
ParseResult parseMode(const char* json, size_t len, char* out, size_t size);

/** A message on the topic `compass`. The target fields are only filled with COMPASS_MODE_TARGET. */
struct CompassMessage {
    char mode[8];  // one of the COMPASS_MODE_*
    int32_t latE6;  // target latitude in micro-degrees
    int32_t lonE6;  // target longitude in micro-degrees
    int radiusM;    // arrival radius in metres (COMPASS_RADIUS_M_MIN..MAX)
};

/** True for one of the COMPASS_MODE_* values. */
bool isCompassMode(const char* value);

/**
 * Parses a message on the topic `compass`. InvalidArgs for an unknown mode, or a target with a missing or
 * out-of-range field; `out` is then all zero (empty mode).
 */
ParseResult parseCompass(const char* json, size_t len, CompassMessage& out);

/**
 * Builds a compass message (the form the backend sends), e.g. to keep it in NVS and parse it again at boot.
 * The target fields are only written with COMPASS_MODE_TARGET.
 */
size_t buildCompass(char* buf, size_t size, const CompassMessage& message);

/** True for a part that can send a diag message (DIAG_COMPONENT_*). */
bool isDiagComponent(const char* id);

/** The error code for an ack; nullptr for Ok. */
const char* errorCode(ParseResult result);

}  // namespace contract
