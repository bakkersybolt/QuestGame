#include "time_sync.h"

#include <Arduino.h>
#include <time.h>

#include "remote_log.h"
#include "wifi_link.h"

namespace time_sync {

namespace {
constexpr const char* NTP_SERVER = "pool.ntp.org";
constexpr const char* TIME_ZONE = "CET-1CEST,M3.5.0,M10.5.0/3";  // Europe/Amsterdam with daylight saving
constexpr time_t VALID_AFTER = 1700000000;                        // 2023-11-14: before that the clock is not set
constexpr unsigned long CHECK_INTERVAL_MS = 1000;

bool started = false;
bool isSynced = false;
unsigned long lastCheck = 0;
}  // namespace

void maintain() {
    if (isSynced) {
        return;
    }
    if (!started) {
        if (!wifi_link::connected()) {
            return;
        }
        configTzTime(TIME_ZONE, NTP_SERVER);  // non-blocking: SNTP runs in the lwIP task
        started = true;
        lastCheck = millis();
        return;
    }
    if (millis() - lastCheck < CHECK_INTERVAL_MS) {
        return;
    }
    lastCheck = millis();
    time_t now = time(nullptr);
    if (now < VALID_AFTER) {
        return;
    }
    isSynced = true;
    struct tm local;
    localtime_r(&now, &local);
    char text[24];
    strftime(text, sizeof(text), "%Y-%m-%d %H:%M:%S", &local);
    LOG_INFO("Tijd gelijkgezet: %s", text);
}

bool synced() {
    return isSynced;
}

}  // namespace time_sync
