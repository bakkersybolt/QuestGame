#pragma once

#include <stddef.h>
#include <stdint.h>

#include "messages.h"

// The continuous log of the communicator without Arduino code (tested natively in test/test_log_format/):
//   ChunkBuilder   one chunk (at most a minute) second by second, a signals object every LOG_SIGNAL_INTERVAL_S
//   encode/decode  a chunk as a fixed record of RECORD_SIZE bytes with a CRC, the form on LittleFS
//   Index          per session the boot time and the acknowledged prefix (the small index file)
//   serialize      a stored chunk as log_chunk message (through contract::buildLogChunk)
// The message format is the contract (contract/messages.json); the file format is only the device's own.
namespace log_format {

/** One chunk under construction. Steps are clamped to the contract limits, an unknown code becomes '-'. */
class ChunkBuilder {
public:
    /** Starts an empty chunk; `startMs` is the uptime of its first second. */
    void start(const char* sessionId, uint32_t startMs);
    void reset();
    bool started() const { return started_; }
    uint8_t seconds() const { return chunk_.seconds; }
    bool full() const;
    /** Adds one second; ignored when the chunk is full or not started. */
    void addSecond(char activity, int steps);
    /** True when the second just added should get a signals object (t = 0, 10, 20, ...). */
    bool signalDue() const;
    /** Adds the signals of the second just added (its t is set here). */
    void addSignal(const contract::LogSignal& signal);
    const contract::LogChunk& chunk() const { return chunk_; }

private:
    contract::LogChunk chunk_{};
    bool started_ = false;
};

// --- Records on flash -----------------------------------------------------------------------------------------

constexpr uint8_t RECORD_VERSION = 1;
/** Bytes per stored chunk (fixed, so a chunk is found at seq % CHUNKS_PER_FILE * RECORD_SIZE). */
constexpr size_t RECORD_SIZE = 220;
/** Chunks per file: one hour of full minutes (LittleFS takes at least 4 KB per file). */
constexpr uint32_t CHUNKS_PER_FILE = 60;

/** Writes `chunk` (seq included, bootEpoch not) as RECORD_SIZE bytes; false when it breaks the contract limits. */
bool encode(const contract::LogChunk& chunk, uint8_t* out, size_t size);
/** Reads a record; false for a wrong version, a bad CRC (torn write) or values outside the limits. */
bool decode(const uint8_t* data, size_t size, contract::LogChunk& out);

/** "/log/<session>_<file>.bin" with file = seq / CHUNKS_PER_FILE. */
bool filePath(char* buf, size_t size, const char* sessionId, uint32_t fileNo);
/** Reads a name "<session>_<file>.bin" (without directory); false for anything else. */
bool parseFileName(const char* name, char* sessionId, uint32_t& fileNo);

// --- Index ----------------------------------------------------------------------------------------------------

struct IndexEntry {
    char sessionId[contract::LOG_SESSION_ID_LENGTH + 1];
    uint32_t bootEpoch;  // 0 = no clock time in that session
    uint32_t acked;      // every seq below this is acknowledged by the backend
};

constexpr size_t MAX_SESSIONS = 24;
constexpr size_t INDEX_HEADER_SIZE = 8;
constexpr size_t INDEX_ENTRY_SIZE = 16;
constexpr size_t INDEX_MAX_SIZE = INDEX_HEADER_SIZE + MAX_SESSIONS * INDEX_ENTRY_SIZE + 2;

/** The index file; returns its length (0 when `size` is too small or count > MAX_SESSIONS). */
size_t encodeIndex(const IndexEntry* entries, size_t count, uint8_t* out, size_t size);
/** Reads the index file; false when it is damaged (then nothing is trusted). */
bool decodeIndex(const uint8_t* data, size_t size, IndexEntry* out, size_t max, size_t& count);

// --- Sending --------------------------------------------------------------------------------------------------

/** Unix seconds of the boot from the clock and the uptime; 0 when the clock is not set (before LOG_BOOT_EPOCH_MIN). */
uint32_t bootEpoch(uint32_t nowEpoch, uint32_t uptimeMs);

/** The log_chunk message of a stored chunk with the boot time of its session (0 = null). */
size_t serialize(const contract::LogChunk& chunk, uint32_t bootEpoch, char* buf, size_t size);

/** A new session id from a random number: 8 lowercase hex characters. */
void sessionId(uint32_t random, char* out, size_t size);

}  // namespace log_format
