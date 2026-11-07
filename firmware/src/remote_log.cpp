#include "remote_log.h"

#include <Arduino.h>
#include <stdarg.h>

#include "messages.h"
#include "mqtt_link.h"

#ifndef REMOTE_LOG_LEVEL
#define REMOTE_LOG_LEVEL 1
#endif

namespace remote_log {

namespace {
void vlog(const char* component, contract::LogLevel level, const char* fmt, va_list args) {
    char msg[192];
    vsnprintf(msg, sizeof(msg), fmt, args);

    if (component) {
        Serial.printf("[%s] (%s) %s\n", contract::LOG_LEVEL_NAMES[static_cast<int>(level)], component, msg);
    } else {
        Serial.printf("[%s] %s\n", contract::LOG_LEVEL_NAMES[static_cast<int>(level)], msg);
    }

    if (static_cast<int>(level) >= REMOTE_LOG_LEVEL && mqtt_link::connected()) {
        char payload[288];
        if (contract::buildLog(payload, sizeof(payload), level, msg, component)) {
            mqtt_link::publish(contract::KIND_LOG, payload, 0, false);
        }
    }
}
}  // namespace

void logf(contract::LogLevel level, const char* fmt, ...) {
    va_list args;
    va_start(args, fmt);
    vlog(nullptr, level, fmt, args);
    va_end(args);
}

void logc(const char* component, contract::LogLevel level, const char* fmt, ...) {
    va_list args;
    va_start(args, fmt);
    vlog(component, level, fmt, args);
    va_end(args);
}

}  // namespace remote_log
