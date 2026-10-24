#pragma once

#include "contract.h"

// Logging to the serial monitor and, when connected, to devices/<id>/log over MQTT.
// `appcreator dev` shows both: [esp32] for USB, [<device_id>] for MQTT.
// REMOTE_LOG_LEVEL (platformio.ini) sets the lowest level sent over MQTT: 0 debug, 1 info, 2 warn, 3 error.
namespace remote_log {

void logf(contract::LogLevel level, const char* fmt, ...) __attribute__((format(printf, 2, 3)));

}  // namespace remote_log

#define LOG_DEBUG(...) remote_log::logf(contract::LogLevel::Debug, __VA_ARGS__)
#define LOG_INFO(...) remote_log::logf(contract::LogLevel::Info, __VA_ARGS__)
#define LOG_WARN(...) remote_log::logf(contract::LogLevel::Warn, __VA_ARGS__)
#define LOG_ERROR(...) remote_log::logf(contract::LogLevel::Error, __VA_ARGS__)
