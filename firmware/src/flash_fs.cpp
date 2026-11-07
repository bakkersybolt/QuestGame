#include "flash_fs.h"

#include <Arduino.h>
#include <LittleFS.h>

#include "remote_log.h"

namespace flash_fs {

namespace {

// Partition label of the data partition in partitions_16MB.csv (it holds LittleFS, see platformio.ini)
constexpr const char* PARTITION = "spiffs";
// The voice file, a log file being written and one being read for sending, plus the index
constexpr uint8_t MAX_OPEN_FILES = 6;

bool isMounted = false;

}  // namespace

void begin() {
    if (isMounted) {
        return;
    }
    isMounted = LittleFS.begin(false, "/littlefs", MAX_OPEN_FILES, PARTITION);
    if (!isMounted) {
        LOG_WARN("LittleFS niet gevonden: geen stem en geen log op flash (eerst pio run -t uploadfs)");
        return;
    }
    LOG_INFO("LittleFS: %u van %u kB gebruikt", static_cast<unsigned>(LittleFS.usedBytes() / 1024),
             static_cast<unsigned>(LittleFS.totalBytes() / 1024));
}

bool mounted() {
    return isMounted;
}

size_t totalBytes() {
    return isMounted ? LittleFS.totalBytes() : 0;
}

size_t usedBytes() {
    return isMounted ? LittleFS.usedBytes() : 0;
}

}  // namespace flash_fs
