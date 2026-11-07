#include "log_store.h"

#include <Arduino.h>
#include <LittleFS.h>
#include <WiFi.h>
#include <math.h>
#include <string.h>
#include <time.h>

#include "activity.h"
#include "compass.h"
#include "components.h"
#include "flash_fs.h"
#include "led_ring.h"
#include "log_format.h"
#include "remote_log.h"
#include "sensors.h"
#include "time_sync.h"

namespace log_store {

namespace {

using log_format::CHUNKS_PER_FILE;
using log_format::RECORD_SIZE;

constexpr const char* DIRECTORY = "/log";
constexpr const char* INDEX_PATH = "/log/index.bin";
constexpr const char* INDEX_TMP_PATH = "/log/index.tmp";
constexpr unsigned long SECOND_MS = 1000;
// Behind by more than this (OTA, a long flash write): the running chunk is closed and a new one starts now
constexpr unsigned long MAX_LAG_MS = 2000;
// Keep this much of LittleFS free (the voice must still fit an update); resume logging at twice as much
constexpr size_t RESERVE_BYTES = 64 * 1024;
constexpr unsigned long INDEX_WRITE_GAP_MS = 5000;
constexpr int MAX_WRITE_ATTEMPTS = 3;
// A home wifi seen missing (WL_NO_SSID_AVAIL) counts as "not visible" this long
constexpr unsigned long WIFI_VERDICT_MS = 90000;
constexpr float BATTERY_LOW_PCT = 10.0f;
constexpr float BATTERY_STOP_PCT = 5.0f;
constexpr float BATTERY_RESUME_PCT = 8.0f;
constexpr int ACK_MASK_BITS = 64;

struct Session {
    char id[contract::LOG_SESSION_ID_LENGTH + 1];
    uint32_t bootEpoch;  // 0 = no clock time
    uint32_t written;    // chunks 0..written-1 are on flash
    uint32_t acked;      // every seq below is acknowledged
    uint64_t ackMask;    // bit i: seq acked + i acknowledged (out of order)
    uint32_t firstFile;  // lowest file number that may still exist
};

bool enabled = false;
Session sessions[log_format::MAX_SESSIONS];
size_t sessionCount = 0;
char currentId[contract::LOG_SESSION_ID_LENGTH + 1] = "";

log_format::ChunkBuilder builder;
activity::Window window;
unsigned long nextTick = 0;
bool haveSteps = false;
uint16_t lastSteps = 0;
unsigned long lastNoSsid = 0;
bool sawNoSsid = false;

// A finished chunk waiting to be written (one per maintain call, retried a few times)
contract::LogChunk toWrite;
bool writePending = false;
int writeAttempts = 0;

bool isFull = false;
bool batteryLow = false;
bool batteryStopped = false;
bool indexDirty = false;
unsigned long lastIndexWrite = 0;
constexpr unsigned long FULL_CHECK_MS = 60000;
unsigned long lastFullCheck = 0;

Session* find(const char* id) {
    for (size_t i = 0; i < sessionCount; i++) {
        if (strcmp(sessions[i].id, id) == 0) return &sessions[i];
    }
    return nullptr;
}

Session* add(const char* id) {
    if (sessionCount >= log_format::MAX_SESSIONS) return nullptr;
    Session& s = sessions[sessionCount++];
    memset(&s, 0, sizeof(s));
    snprintf(s.id, sizeof(s.id), "%s", id);
    return &s;
}

Session* current() {
    return find(currentId);
}

bool isCurrent(const Session& s) {
    return strcmp(s.id, currentId) == 0;
}

void setFull(bool full, const char* reason) {
    if (full == isFull) return;
    isFull = full;
    components::setLogFull(full);
    led_ring::setStorageFull(full);
    if (full) {
        LOG_WARN("Log: %s (%s): loggen gestopt, er wordt niets overschreven", contract::ERROR_STORAGE_FULL, reason);
    } else {
        LOG_INFO("Log: weer ruimte, loggen gaat verder");
    }
}

size_t freeBytes() {
    size_t total = flash_fs::totalBytes();
    size_t used = flash_fs::usedBytes();
    return total > used ? total - used : 0;
}

bool writeIndex() {
    log_format::IndexEntry entries[log_format::MAX_SESSIONS];
    for (size_t i = 0; i < sessionCount; i++) {
        memcpy(entries[i].sessionId, sessions[i].id, sizeof(entries[i].sessionId));
        entries[i].bootEpoch = sessions[i].bootEpoch;
        entries[i].acked = sessions[i].acked;
    }
    uint8_t buf[log_format::INDEX_MAX_SIZE];
    size_t length = log_format::encodeIndex(entries, sessionCount, buf, sizeof(buf));
    if (length == 0) return false;
    File file = LittleFS.open(INDEX_TMP_PATH, FILE_WRITE);
    if (!file) return false;
    bool ok = file.write(buf, length) == length;
    file.close();
    if (!ok) return false;
    if (!LittleFS.rename(INDEX_TMP_PATH, INDEX_PATH)) {
        LittleFS.remove(INDEX_PATH);
        return LittleFS.rename(INDEX_TMP_PATH, INDEX_PATH);
    }
    return true;
}

void loadIndex() {
    File file = LittleFS.open(INDEX_PATH, FILE_READ);
    if (!file) return;
    uint8_t buf[log_format::INDEX_MAX_SIZE];
    size_t length = file.read(buf, sizeof(buf));
    file.close();
    log_format::IndexEntry entries[log_format::MAX_SESSIONS];
    size_t count = 0;
    if (!log_format::decodeIndex(buf, length, entries, log_format::MAX_SESSIONS, count)) {
        LOG_WARN("Log: index beschadigd, opnieuw opgebouwd uit de bestanden (stukken kunnen dubbel gaan)");
        return;
    }
    for (size_t i = 0; i < count; i++) {
        Session* s = add(entries[i].sessionId);
        if (!s) break;
        s->bootEpoch = entries[i].bootEpoch;
        s->acked = entries[i].acked;
        s->firstFile = UINT32_MAX;  // set from the files below
    }
}

/** Reads the files in /log: chunks written per session, files to delete, sessions without index entry. */
void scanFiles() {
    if (!LittleFS.exists(DIRECTORY)) {
        LittleFS.mkdir(DIRECTORY);
    }
    File dir = LittleFS.open(DIRECTORY);
    if (!dir || !dir.isDirectory()) {
        LOG_WARN("Log: map %s niet te openen", DIRECTORY);
        return;
    }
    for (File file = dir.openNextFile(); file; file = dir.openNextFile()) {
        char id[contract::LOG_SESSION_ID_LENGTH + 1];
        uint32_t fileNo = 0;
        const char* name = file.name();
        const char* slash = strrchr(name, '/');
        if (slash) name = slash + 1;
        bool ours = log_format::parseFileName(name, id, fileNo);
        size_t records = file.size() / RECORD_SIZE;  // a torn last record does not count
        file.close();
        if (!ours) continue;
        Session* s = find(id);
        if (!s) {
            // Files without an index entry (the index got lost): nothing of it counts as acknowledged
            s = add(id);
            if (!s) continue;
            s->acked = UINT32_MAX;
            s->firstFile = UINT32_MAX;
        }
        uint32_t end = fileNo * CHUNKS_PER_FILE + static_cast<uint32_t>(records);
        if (end > s->written) s->written = end;
        if (fileNo < s->firstFile) s->firstFile = fileNo;
    }
    dir.close();
    for (size_t i = 0; i < sessionCount; i++) {
        Session& s = sessions[i];
        if (s.firstFile == UINT32_MAX) s.firstFile = s.acked == UINT32_MAX ? 0 : s.acked / CHUNKS_PER_FILE;
        if (s.acked == UINT32_MAX) s.acked = s.firstFile * CHUNKS_PER_FILE;
        if (s.acked > s.written) s.acked = s.written;
    }
}

/** Deletes at most one file that is fully acknowledged; drops sessions that are done. Returns true when it did. */
bool cleanupStep() {
    char path[40];
    for (size_t i = 0; i < sessionCount; i++) {
        Session& s = sessions[i];
        bool done = !isCurrent(s) && s.acked >= s.written;
        uint32_t fileEnd = (s.firstFile + 1) * CHUNKS_PER_FILE;
        bool fileDone = s.firstFile * CHUNKS_PER_FILE < s.written && fileEnd <= s.acked;
        if (fileDone || (done && s.firstFile * CHUNKS_PER_FILE < s.written)) {
            if (log_format::filePath(path, sizeof(path), s.id, s.firstFile) && LittleFS.exists(path)) {
                LittleFS.remove(path);
            }
            s.firstFile++;
            return true;
        }
        if (done) {
            LOG_INFO("Log: sessie %s helemaal bevestigd (%lu stukken)", s.id, static_cast<unsigned long>(s.written));
            for (size_t j = i + 1; j < sessionCount; j++) sessions[j - 1] = sessions[j];
            sessionCount--;
            indexDirty = true;
            return true;
        }
    }
    return false;
}

bool writeChunk(const contract::LogChunk& chunk) {
    uint8_t record[RECORD_SIZE];
    char path[40];
    uint32_t offset = (chunk.seq % CHUNKS_PER_FILE) * RECORD_SIZE;
    if (!log_format::encode(chunk, record, sizeof(record)) ||
        !log_format::filePath(path, sizeof(path), chunk.sessionId, chunk.seq / CHUNKS_PER_FILE)) {
        return false;
    }
    // A new file starts empty; otherwise the record goes exactly at its place (never misaligned by an earlier
    // failed write)
    File file = LittleFS.open(path, offset == 0 ? FILE_WRITE : "r+");
    if (!file) return false;
    bool ok = file.seek(offset) && file.write(record, sizeof(record)) == sizeof(record);
    file.close();
    return ok;
}

/** Writes the finished chunk (one attempt per call). */
void writeStep() {
    Session* s = current();
    if (!s) {
        s = add(currentId);
        if (!s) {
            setFull(true, "te veel sessies wachten op versturen");
            writePending = false;
            return;
        }
        indexDirty = true;
    }
    if (freeBytes() < RESERVE_BYTES) {
        setFull(true, "LittleFS vol");
        writePending = false;
        return;
    }
    toWrite.seq = s->written;
    if (writeChunk(toWrite)) {
        s->written++;
        writePending = false;
        writeAttempts = 0;
        if (s->written == 1) indexDirty = true;
        LOGC_DEBUG(contract::COMPONENT_STORAGE, "Log: stuk %s/%lu weggeschreven (%u s)", s->id,
                   static_cast<unsigned long>(toWrite.seq), toWrite.seconds);
        return;
    }
    if (++writeAttempts >= MAX_WRITE_ATTEMPTS) {
        LOG_ERROR("Log: stuk %s/%lu niet weggeschreven, overgeslagen", s->id, static_cast<unsigned long>(toWrite.seq));
        writePending = false;
        writeAttempts = 0;
    }
}

/** Closes the running chunk: it is written in the next maintain call. */
void closeChunk() {
    if (!builder.started() || builder.seconds() == 0) {
        builder.reset();
        return;
    }
    if (writePending) {
        // The previous one is still not written (flash trouble): this one is lost rather than block the loop
        LOG_WARN("Log: vorig stuk nog niet weggeschreven, %u s overgeslagen", builder.seconds());
    } else if (!isFull) {
        toWrite = builder.chunk();
        writePending = true;
        writeAttempts = 0;
    }
    builder.reset();
}

int16_t wifiSignal(unsigned long now) {
    wl_status_t status = WiFi.status();
    if (status == WL_CONNECTED) {
        int rssi = WiFi.RSSI();
        return rssi < 0 ? static_cast<int16_t>(rssi) : contract::LOG_WIFI_NOT_MEASURED;
    }
    if (status == WL_NO_SSID_AVAIL) {
        lastNoSsid = now;
        sawNoSsid = true;
    }
    if (sawNoSsid && now - lastNoSsid < WIFI_VERDICT_MS) {
        return contract::LOG_WIFI_NOT_VISIBLE;
    }
    return contract::LOG_WIFI_NOT_MEASURED;
}

contract::LogSignal signals(unsigned long now) {
    contract::LogSignal s = contract::emptyLogSignal(0);
    if (sensors::gpsWorking()) s.gpsSats = static_cast<int8_t>(sensors::gpsSatellites());
    s.tempC = sensors::temperatureC();
    s.humidity = sensors::humidityPct();
    s.wifiRssi = wifiSignal(now);
    float battery = sensors::batteryPercent();
    if (!isnan(battery)) s.batteryPct = static_cast<int8_t>(lroundf(battery < 0 ? 0 : battery > 100 ? 100 : battery));
    // Only in compass mode target with a fix: the distance, never the position (privacy)
    contract::Measurement items[2];
    size_t n = compass::measurements(items, 2);
    for (size_t i = 0; i < n; i++) {
        if (strcmp(items[i].key, contract::MEASURE_TARGET_DISTANCE_M) == 0 && !isnan(items[i].value)) {
            s.targetDistanceM = static_cast<int32_t>(lround(items[i].value));
        }
    }
    return s;
}

void checkBattery() {
    float pct = sensors::batteryPercent();
    if (isnan(pct)) return;
    if (!batteryLow && pct < BATTERY_LOW_PCT) {
        batteryLow = true;
        LOG_WARN("Log: batterij %.0f%%, lopend stuk weggeschreven", pct);
        closeChunk();
    } else if (batteryLow && pct >= BATTERY_LOW_PCT + 2.0f) {
        batteryLow = false;
    }
    if (!batteryStopped && pct < BATTERY_STOP_PCT) {
        batteryStopped = true;
        LOG_WARN("Log: batterij %.0f%%, loggen gestopt", pct);
        closeChunk();
    } else if (batteryStopped && pct >= BATTERY_RESUME_PCT) {
        batteryStopped = false;
        LOG_INFO("Log: batterij %.0f%%, loggen gaat verder", pct);
    }
}

/** One second of the log, `tickMs` = the uptime it belongs to. */
void second(unsigned long tickMs) {
    uint16_t total = 0;
    int steps = activity::UNKNOWN_STEPS;
    if (sensors::readStepCounter(total)) {
        steps = haveSteps ? activity::stepsBetween(lastSteps, total) : 0;
        lastSteps = total;
        haveSteps = true;
    } else {
        haveSteps = false;
    }
    char code = window.push(steps);

    checkBattery();
    if (batteryStopped || isFull) {
        builder.reset();
        return;
    }
    if (!builder.started()) {
        builder.start(currentId, static_cast<uint32_t>(tickMs));
    }
    builder.addSecond(code, steps < 0 ? 0 : steps);
    if (builder.signalDue()) {
        builder.addSignal(signals(tickMs));
    }
    if (builder.full()) {
        closeChunk();
    }
}

void maintainClock() {
    Session* s = current();
    if (s && s->bootEpoch == 0 && time_sync::synced()) {
        s->bootEpoch = log_format::bootEpoch(static_cast<uint32_t>(time(nullptr)), millis());
        if (s->bootEpoch != 0) {
            indexDirty = true;
            lastIndexWrite = millis() - INDEX_WRITE_GAP_MS;  // write it soon
        }
    }
}

}  // namespace

void begin() {
    log_format::sessionId(esp_random(), currentId, sizeof(currentId));
    nextTick = millis() + SECOND_MS;
    if (!flash_fs::mounted()) {
        LOG_WARN("Log: geen LittleFS, het log wordt niet bewaard (sessie %s)", currentId);
        return;
    }
    enabled = true;
    loadIndex();
    scanFiles();
    if (!add(currentId)) {
        setFull(true, "te veel sessies wachten op versturen");
    }
    indexDirty = true;
    LOG_INFO("Log: sessie %s, %lu stukken wachten op versturen (%u sessies), %u kB vrij", currentId,
             static_cast<unsigned long>(pending()), static_cast<unsigned>(sessionCount - 1),
             static_cast<unsigned>(freeBytes() / 1024));
}

void maintain() {
    if (!enabled) return;
    unsigned long now = millis();
    if (static_cast<long>(now - nextTick) >= 0) {
        if (now - nextTick > MAX_LAG_MS) {
            closeChunk();  // a gap in the uptime: the next chunk starts with its own start_ms
            nextTick = now;
        }
        unsigned long tick = nextTick;
        nextTick += SECOND_MS;
        second(tick);
        return;  // one flash step per loop at most
    }
    if (writePending) {
        writeStep();
        return;
    }
    maintainClock();
    if (indexDirty && now - lastIndexWrite >= INDEX_WRITE_GAP_MS) {
        lastIndexWrite = now;
        if (writeIndex()) {
            indexDirty = false;
        } else {
            LOG_WARN("Log: index niet weggeschreven, nieuwe poging over %lu s", INDEX_WRITE_GAP_MS / 1000);
        }
        return;
    }
    if (cleanupStep()) {
        return;
    }
    if (isFull && now - lastFullCheck >= FULL_CHECK_MS) {
        lastFullCheck = now;  // not too often: usedBytes() walks the file system
        if (sessionCount < log_format::MAX_SESSIONS && freeBytes() >= 2 * RESERVE_BYTES) setFull(false, "");
    }
}

const char* sessionId() {
    return currentId;
}

bool full() {
    return isFull;
}

uint32_t pending() {
    uint32_t total = 0;
    for (size_t i = 0; i < sessionCount; i++) {
        const Session& s = sessions[i];
        uint32_t open = s.written > s.acked ? s.written - s.acked : 0;
        uint32_t ackedAhead = static_cast<uint32_t>(__builtin_popcountll(s.ackMask));
        total += open > ackedAhead ? open - ackedAhead : 0;
    }
    return total;
}

bool next(const Ref* after, Ref& out) {
    size_t startSession = 0;
    uint32_t startSeq = 0;
    bool fromAfter = false;
    if (after) {
        for (size_t i = 0; i < sessionCount; i++) {
            if (strcmp(sessions[i].id, after->sessionId) == 0) {
                startSession = i;
                startSeq = after->seq + 1;
                fromAfter = true;
                break;
            }
        }
    }
    for (size_t i = startSession; i < sessionCount; i++) {
        const Session& s = sessions[i];
        uint32_t seq = (fromAfter && i == startSession && startSeq > s.acked) ? startSeq : s.acked;
        for (; seq < s.written; seq++) {
            uint32_t offset = seq - s.acked;
            if (offset < ACK_MASK_BITS && ((s.ackMask >> offset) & 1ULL)) continue;
            memcpy(out.sessionId, s.id, sizeof(out.sessionId));
            out.seq = seq;
            return true;
        }
    }
    return false;
}

bool read(const Ref& ref, contract::LogChunk& chunk, uint32_t& bootEpoch) {
    const Session* s = find(ref.sessionId);
    if (!enabled || !s || ref.seq >= s->written) return false;
    char path[40];
    if (!log_format::filePath(path, sizeof(path), ref.sessionId, ref.seq / CHUNKS_PER_FILE)) return false;
    File file = LittleFS.open(path, FILE_READ);
    if (!file) return false;
    uint8_t record[RECORD_SIZE];
    bool ok = file.seek((ref.seq % CHUNKS_PER_FILE) * RECORD_SIZE) && file.read(record, sizeof(record)) == sizeof(record);
    file.close();
    if (!ok || !log_format::decode(record, sizeof(record), chunk) || chunk.seq != ref.seq ||
        strcmp(chunk.sessionId, ref.sessionId) != 0) {
        return false;
    }
    bootEpoch = s->bootEpoch;
    return true;
}

bool acknowledge(const char* id, uint32_t seq) {
    Session* s = find(id);
    if (!s || seq >= s->written || seq < s->acked) return false;
    uint32_t offset = seq - s->acked;
    if (offset >= ACK_MASK_BITS) return false;  // far ahead of the window: it comes again
    if ((s->ackMask >> offset) & 1ULL) return false;
    s->ackMask |= 1ULL << offset;
    while (s->ackMask & 1ULL) {
        s->ackMask >>= 1;
        s->acked++;
        indexDirty = true;
    }
    return true;
}

}  // namespace log_store
