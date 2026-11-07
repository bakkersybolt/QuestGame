#include "voice.h"

#include <Arduino.h>
#include <LittleFS.h>

#include "audio.h"
#include "contract.h"
#include "remote_log.h"
#include "wav.h"

namespace voice {

namespace {

// Partition label of the data partition in partitions_16MB.csv (it holds LittleFS, see platformio.ini)
constexpr const char* PARTITION = "spiffs";
constexpr const char* DIRECTORY = "/phrases/";
// Fixed volume (PoC): the WAVs are normalised to just below full scale; the amplifier runs on the battery
constexpr uint8_t VOLUME_PCT = 40;
constexpr size_t CHUNK_FRAMES = 256;  // 512 bytes from the file per read
constexpr int MAX_CHUNKS_PER_CALL = 8;

bool mounted = false;
File file;
char current[32] = "";
uint32_t remaining = 0;  // bytes of samples still to read
int16_t mono[CHUNK_FRAMES];
int16_t stereo[CHUNK_FRAMES * 2];
size_t pendingStart = 0;  // frames of `stereo` already written
size_t pendingFrames = 0;  // frames of `stereo` still to write

void stop() {
    if (file) {
        file.close();
    }
    remaining = 0;
    pendingStart = pendingFrames = 0;
    current[0] = '\0';
}

void finish() {
    LOGC_DEBUG(contract::COMPONENT_SPEAKER, "Stem klaar: %s", current);
    stop();
}

void fail(const char* key, const char* reason) {
    LOGC_WARN(contract::COMPONENT_SPEAKER, "Stem: %s%s.wav %s, piep", DIRECTORY, key, reason);
    audio::beep();
}

}  // namespace

void begin() {
    // No formatting when mounting fails: an empty or foreign partition just means "no phrases" (beep)
    mounted = LittleFS.begin(false, "/littlefs", 4, PARTITION);
    if (!mounted) {
        LOGC_WARN(contract::COMPONENT_SPEAKER, "Stem: LittleFS niet gevonden (eerst pio run -t uploadfs)");
        return;
    }
    LOGC_INFO(contract::COMPONENT_SPEAKER, "Stem: LittleFS %u van %u kB gebruikt",
              static_cast<unsigned>(LittleFS.usedBytes() / 1024), static_cast<unsigned>(LittleFS.totalBytes() / 1024));
}

bool play(const char* key) {
    stop();
    if (!audio::speakerReady()) {
        LOGC_WARN(contract::COMPONENT_SPEAKER, "Stem: %s niet afgespeeld, de speaker is niet gestart", key);
        return false;
    }
    char path[64];
    snprintf(path, sizeof(path), "%s%s.wav", DIRECTORY, key);
    if (!mounted || !LittleFS.exists(path)) {
        fail(key, mounted ? "ontbreekt" : "ontbreekt (geen LittleFS)");
        return false;
    }
    file = LittleFS.open(path, "r");
    if (!file) {
        fail(key, "kan niet open");
        return false;
    }
    uint8_t header[wav::HEADER_READ];
    size_t got = file.read(header, sizeof(header));
    wav::Format format;
    wav::Result result = wav::parseHeader(header, got, static_cast<uint32_t>(file.size()), format);
    if (result != wav::Result::Ok || !file.seek(format.dataOffset)) {
        stop();
        fail(key, wav::describe(result));
        return false;
    }
    remaining = format.dataSize;
    snprintf(current, sizeof(current), "%s", key);
    LOGC_INFO(contract::COMPONENT_SPEAKER, "Stem: %s (%.1f s)", key, wav::durationMs(format) / 1000.0);
    maintain();  // fill the DMA buffers right away
    return true;
}

bool playing() {
    return static_cast<bool>(file);
}

void maintain() {
    if (!file || audio::toneActive()) {
        return;  // a test tone or beep plays: wait for it
    }
    for (int i = 0; i < MAX_CHUNKS_PER_CALL; i++) {
        if (pendingFrames == 0) {
            if (remaining == 0) {
                finish();
                return;
            }
            size_t want = remaining < sizeof(mono) ? remaining : sizeof(mono);
            size_t got = file.read(reinterpret_cast<uint8_t*>(mono), want);
            got -= got % sizeof(int16_t);
            if (got == 0) {
                finish();  // file shorter than its header said
                return;
            }
            remaining -= got;
            pendingStart = 0;
            pendingFrames = got / sizeof(int16_t);
            wav::monoToStereo(mono, pendingFrames, stereo, VOLUME_PCT);
        }
        size_t written = audio::writeSpeaker(stereo + pendingStart * 2, pendingFrames);
        pendingStart += written;
        pendingFrames -= written;
        if (pendingFrames > 0) {
            return;  // DMA buffers full: continue in the next loop
        }
    }
}

}  // namespace voice
