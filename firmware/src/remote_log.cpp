#include "remote_log.h"

#include <Arduino.h>
#include <stdarg.h>

#include "messages.h"
#include "mqtt_link.h"

#ifndef REMOTE_LOG_LEVEL
#define REMOTE_LOG_LEVEL 1
#endif

namespace remote_log {

void logf(contract::LogLevel level, const char* fmt, ...) {
    char msg[192];
    va_list args;
    va_start(args, fmt);
    vsnprintf(msg, sizeof(msg), fmt, args);
    va_end(args);

    Serial.printf("[%s] %s\n", contract::LOG_LEVEL_NAMES[static_cast<int>(level)], msg);

    if (static_cast<int>(level) >= REMOTE_LOG_LEVEL && mqtt_link::connected()) {
        char payload[256];
        if (contract::buildLog(payload, sizeof(payload), level, msg)) {
            mqtt_link::publish(contract::KIND_LOG, payload, 0, false);
        }
    }
}

}  // namespace remote_log
