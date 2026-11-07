#pragma once

#include <stddef.h>
#include <stdint.h>

#include "messages.h"

// The continuous log of the communicator (sprint 6): as long as it is on, it notes every second the activity
// (lib/activity) and the steps, and every 10 s the outdoor signals (satellites, home wifi, temperature, humidity,
// battery, distance to the target in compass mode target; never a position). A full minute is one chunk.
//
// On LittleFS (flash_fs), next to the voice:
//   /log/<session>_<n>.bin   chunks n*60 .. n*60+59 of a session, fixed records (lib/log_format, RECORD_SIZE)
//   /log/index.bin           per session the boot time and the acknowledged prefix (written via index.tmp)
// A session is one boot (random id). A chunk is deleted only after the backend acknowledged it (log_sync); a file
// goes once all its chunks are acknowledged. With less than RESERVE_BYTES free (or MAX_SESSIONS sessions waiting)
// it stops logging, overwrites nothing, reports storage_full (components, log line) and the ring flashes orange.
// Battery below 10 %: the running chunk is closed and written at once; below 5 % logging stops (until 8 %).
// `pio run -t uploadfs` wipes the log too: only after a full sync.
namespace log_store {

/** A stored chunk: session and sequence number. */
struct Ref {
    char sessionId[contract::LOG_SESSION_ID_LENGTH + 1];
    uint32_t seq;
};

/** Starts a new session and reads what is left on flash; after flash_fs::begin() and sensors::begin(). */
void begin();
/** One second of the log when due, writing a finished chunk, the index and cleaning up; small steps only. */
void maintain();

const char* sessionId();
/** Logging stopped because the store is full. */
bool full();
/** Stored chunks that the backend has not acknowledged yet. */
uint32_t pending();
/** The next stored, unacknowledged chunk after `after` (nullptr: the oldest), oldest session first. */
bool next(const Ref* after, Ref& out);
/** Reads a stored chunk and the boot time of its session (0 = no clock time); false when it is unreadable. */
bool read(const Ref& ref, contract::LogChunk& chunk, uint32_t& bootEpoch);
/** The backend acknowledged a chunk (or it is unreadable and skipped); false for a chunk that is not waiting. */
bool acknowledge(const char* sessionId, uint32_t seq);

}  // namespace log_store
