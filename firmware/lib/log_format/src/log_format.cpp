#include "log_format.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

namespace log_format {

namespace {

constexpr int16_t NO_DECIMAL = INT16_MIN;  // NaN in a stored temperature or humidity
constexpr size_t SIGNAL_SIZE = 13;
constexpr size_t OFFSET_SIGNALS = 139;
constexpr size_t OFFSET_CRC = OFFSET_SIGNALS + contract::LOG_CHUNK_MAX_SIGNALS * SIGNAL_SIZE;  // 217
constexpr uint8_t INDEX_MAGIC[4] = {'Q', 'L', 'I', 'X'};
constexpr uint8_t INDEX_VERSION = 1;

bool isActivityCode(char c) {
    return c != '\0' && strchr(contract::ACTIVITY_CODES, c) != nullptr;
}

uint16_t crc16(const uint8_t* data, size_t size) {
    // CRC-16/CCITT-FALSE
    uint16_t crc = 0xFFFF;
    for (size_t i = 0; i < size; i++) {
        crc ^= static_cast<uint16_t>(data[i]) << 8;
        for (int bit = 0; bit < 8; bit++) {
            crc = (crc & 0x8000) ? static_cast<uint16_t>((crc << 1) ^ 0x1021) : static_cast<uint16_t>(crc << 1);
        }
    }
    return crc;
}

void put16(uint8_t* p, uint16_t v) {
    p[0] = static_cast<uint8_t>(v);
    p[1] = static_cast<uint8_t>(v >> 8);
}

void put32(uint8_t* p, uint32_t v) {
    for (int i = 0; i < 4; i++) p[i] = static_cast<uint8_t>(v >> (8 * i));
}

uint16_t get16(const uint8_t* p) {
    return static_cast<uint16_t>(p[0] | (p[1] << 8));
}

uint32_t get32(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) | (static_cast<uint32_t>(p[1]) << 8) | (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}

int16_t tenths(float value) {
    if (isnan(value) || value < -3000.0f || value > 3000.0f) return NO_DECIMAL;
    return static_cast<int16_t>(lroundf(value * 10.0f));
}

float fromTenths(int16_t value) {
    return value == NO_DECIMAL ? NAN : static_cast<float>(value) / 10.0f;
}

}  // namespace

// --- ChunkBuilder ---------------------------------------------------------------------------------------------

void ChunkBuilder::start(const char* sessionId, uint32_t startMs) {
    chunk_ = contract::LogChunk{};
    snprintf(chunk_.sessionId, sizeof(chunk_.sessionId), "%s", sessionId);
    chunk_.startMs = startMs;
    started_ = true;
}

void ChunkBuilder::reset() {
    chunk_ = contract::LogChunk{};
    started_ = false;
}

bool ChunkBuilder::full() const {
    return chunk_.seconds >= contract::LOG_CHUNK_MAX_SECONDS;
}

void ChunkBuilder::addSecond(char activity, int steps) {
    if (!started_ || full()) return;
    if (steps < contract::LOG_STEPS_MIN) steps = contract::LOG_STEPS_MIN;
    if (steps > contract::LOG_STEPS_MAX) steps = contract::LOG_STEPS_MAX;
    chunk_.activity[chunk_.seconds] = isActivityCode(activity) ? activity : contract::ACTIVITY_UNKNOWN;
    chunk_.steps[chunk_.seconds] = static_cast<uint8_t>(steps);
    chunk_.seconds++;
}

bool ChunkBuilder::signalDue() const {
    return started_ && chunk_.seconds > 0 && (chunk_.seconds - 1) % contract::LOG_SIGNAL_INTERVAL_S == 0 &&
           chunk_.signalCount < contract::LOG_CHUNK_MAX_SIGNALS;
}

void ChunkBuilder::addSignal(const contract::LogSignal& signal) {
    if (!signalDue()) return;
    contract::LogSignal& s = chunk_.signals[chunk_.signalCount++];
    s = signal;
    s.t = static_cast<uint8_t>(chunk_.seconds - 1);
}

// --- Records --------------------------------------------------------------------------------------------------

bool encode(const contract::LogChunk& chunk, uint8_t* out, size_t size) {
    if (size < RECORD_SIZE || !contract::isSessionId(chunk.sessionId) || chunk.seconds < 1 ||
        chunk.seconds > contract::LOG_CHUNK_MAX_SECONDS || chunk.signalCount > contract::LOG_CHUNK_MAX_SIGNALS) {
        return false;
    }
    memset(out, 0, RECORD_SIZE);
    out[0] = RECORD_VERSION;
    memcpy(out + 1, chunk.sessionId, contract::LOG_SESSION_ID_LENGTH);
    put32(out + 9, chunk.seq);
    put32(out + 13, chunk.startMs);
    out[17] = chunk.seconds;
    memcpy(out + 18, chunk.activity, chunk.seconds);
    memcpy(out + 78, chunk.steps, chunk.seconds);
    out[138] = chunk.signalCount;
    for (uint8_t i = 0; i < chunk.signalCount; i++) {
        const contract::LogSignal& s = chunk.signals[i];
        uint8_t* p = out + OFFSET_SIGNALS + i * SIGNAL_SIZE;
        p[0] = s.t;
        p[1] = static_cast<uint8_t>(s.gpsSats);
        put16(p + 2, static_cast<uint16_t>(tenths(s.tempC)));
        put16(p + 4, static_cast<uint16_t>(tenths(s.humidity)));
        put16(p + 6, static_cast<uint16_t>(s.wifiRssi));
        p[8] = static_cast<uint8_t>(s.batteryPct);
        put32(p + 9, static_cast<uint32_t>(s.targetDistanceM));
    }
    put16(out + OFFSET_CRC, crc16(out, OFFSET_CRC));
    return true;
}

bool decode(const uint8_t* data, size_t size, contract::LogChunk& out) {
    out = contract::LogChunk{};
    if (size < RECORD_SIZE || data[0] != RECORD_VERSION || get16(data + OFFSET_CRC) != crc16(data, OFFSET_CRC)) {
        return false;
    }
    memcpy(out.sessionId, data + 1, contract::LOG_SESSION_ID_LENGTH);
    out.sessionId[contract::LOG_SESSION_ID_LENGTH] = '\0';
    out.seq = get32(data + 9);
    out.startMs = get32(data + 13);
    out.seconds = data[17];
    out.signalCount = data[138];
    if (!contract::isSessionId(out.sessionId) || out.seconds < 1 || out.seconds > contract::LOG_CHUNK_MAX_SECONDS ||
        out.signalCount > contract::LOG_CHUNK_MAX_SIGNALS) {
        out = contract::LogChunk{};
        return false;
    }
    memcpy(out.activity, data + 18, out.seconds);
    memcpy(out.steps, data + 78, out.seconds);
    for (uint8_t i = 0; i < out.signalCount; i++) {
        const uint8_t* p = data + OFFSET_SIGNALS + i * SIGNAL_SIZE;
        contract::LogSignal& s = out.signals[i];
        s.t = p[0];
        s.gpsSats = static_cast<int8_t>(p[1]);
        s.tempC = fromTenths(static_cast<int16_t>(get16(p + 2)));
        s.humidity = fromTenths(static_cast<int16_t>(get16(p + 4)));
        s.wifiRssi = static_cast<int16_t>(get16(p + 6));
        s.batteryPct = static_cast<int8_t>(p[8]);
        s.targetDistanceM = static_cast<int32_t>(get32(p + 9));
    }
    return true;
}

bool filePath(char* buf, size_t size, const char* sessionId, uint32_t fileNo) {
    int n = snprintf(buf, size, "/log/%s_%lu.bin", sessionId, static_cast<unsigned long>(fileNo));
    return n > 0 && static_cast<size_t>(n) < size;
}

bool parseFileName(const char* name, char* sessionId, uint32_t& fileNo) {
    // <8 hex>_<digits>.bin
    size_t len = strlen(name);
    const size_t idLen = contract::LOG_SESSION_ID_LENGTH;
    if (len < idLen + 6 || name[idLen] != '_' || strcmp(name + len - 4, ".bin") != 0) return false;
    char id[contract::LOG_SESSION_ID_LENGTH + 1];
    memcpy(id, name, idLen);
    id[idLen] = '\0';
    if (!contract::isSessionId(id)) return false;
    uint32_t value = 0;
    size_t digits = 0;
    for (size_t i = idLen + 1; i < len - 4; i++, digits++) {
        if (name[i] < '0' || name[i] > '9' || digits >= 8) return false;
        value = value * 10 + static_cast<uint32_t>(name[i] - '0');
    }
    if (digits == 0) return false;
    memcpy(sessionId, id, idLen + 1);
    fileNo = value;
    return true;
}

// --- Index ----------------------------------------------------------------------------------------------------

size_t encodeIndex(const IndexEntry* entries, size_t count, uint8_t* out, size_t size) {
    size_t length = INDEX_HEADER_SIZE + count * INDEX_ENTRY_SIZE + 2;
    if (count > MAX_SESSIONS || size < length) return 0;
    memset(out, 0, length);
    memcpy(out, INDEX_MAGIC, 4);
    out[4] = INDEX_VERSION;
    out[5] = static_cast<uint8_t>(count);
    for (size_t i = 0; i < count; i++) {
        uint8_t* p = out + INDEX_HEADER_SIZE + i * INDEX_ENTRY_SIZE;
        memcpy(p, entries[i].sessionId, contract::LOG_SESSION_ID_LENGTH);
        put32(p + 8, entries[i].bootEpoch);
        put32(p + 12, entries[i].acked);
    }
    put16(out + length - 2, crc16(out, length - 2));
    return length;
}

bool decodeIndex(const uint8_t* data, size_t size, IndexEntry* out, size_t max, size_t& count) {
    count = 0;
    if (size < INDEX_HEADER_SIZE + 2 || memcmp(data, INDEX_MAGIC, 4) != 0 || data[4] != INDEX_VERSION) return false;
    size_t n = data[5];
    size_t length = INDEX_HEADER_SIZE + n * INDEX_ENTRY_SIZE + 2;
    if (n > MAX_SESSIONS || n > max || size < length || get16(data + length - 2) != crc16(data, length - 2)) {
        return false;
    }
    for (size_t i = 0; i < n; i++) {
        const uint8_t* p = data + INDEX_HEADER_SIZE + i * INDEX_ENTRY_SIZE;
        memcpy(out[i].sessionId, p, contract::LOG_SESSION_ID_LENGTH);
        out[i].sessionId[contract::LOG_SESSION_ID_LENGTH] = '\0';
        if (!contract::isSessionId(out[i].sessionId)) return false;
        out[i].bootEpoch = get32(p + 8);
        out[i].acked = get32(p + 12);
    }
    count = n;
    return true;
}

// --- Sending --------------------------------------------------------------------------------------------------

uint32_t bootEpoch(uint32_t nowEpoch, uint32_t uptimeMs) {
    uint32_t epoch = nowEpoch - uptimeMs / 1000;
    if (nowEpoch < static_cast<uint32_t>(contract::LOG_BOOT_EPOCH_MIN) ||
        epoch < static_cast<uint32_t>(contract::LOG_BOOT_EPOCH_MIN)) {
        return 0;
    }
    return epoch;
}

size_t serialize(const contract::LogChunk& chunk, uint32_t bootEpoch, char* buf, size_t size) {
    contract::LogChunk copy = chunk;
    copy.bootEpoch = bootEpoch;
    return contract::buildLogChunk(buf, size, copy);
}

void sessionId(uint32_t random, char* out, size_t size) {
    snprintf(out, size, "%08lx", static_cast<unsigned long>(random));
}

}  // namespace log_format
