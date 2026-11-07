#pragma once

#include "contract.h"

// Logging to the serial monitor and, when connected, to devices/<id>/log over MQTT.
// `appcreator dev` shows both: [esp32] for USB, [<device_id>] for MQTT.
// REMOTE_LOG_LEVEL (platformio.ini) sets the lowest level sent over MQTT: 0 debug, 1 info, 2 warn, 3 error.
namespace remote_log {

void logf(contract::LogLevel level, const char* fmt, ...) __attribute__((format(printf, 2, 3)));
/** The same, about one part (a COMPONENT_* id): the app files the line under that part on the Debug tab. */
void logc(const char* component, contract::LogLevel level, const char* fmt, ...) __attribute__((format(printf, 3, 4)));

}  // namespace remote_log

#define LOG_DEBUG(...) remote_log::logf(contract::LogLevel::Debug, __VA_ARGS__)
#define LOG_INFO(...) remote_log::logf(contract::LogLevel::Info, __VA_ARGS__)
#define LOG_WARN(...) remote_log::logf(contract::LogLevel::Warn, __VA_ARGS__)
#define LOG_ERROR(...) remote_log::logf(contract::LogLevel::Error, __VA_ARGS__)

// About one part, e.g. LOGC_INFO(contract::COMPONENT_GPS, "...")
#define LOGC_DEBUG(component, ...) remote_log::logc(component, contract::LogLevel::Debug, __VA_ARGS__)
#define LOGC_INFO(component, ...) remote_log::logc(component, contract::LogLevel::Info, __VA_ARGS__)
#define LOGC_WARN(component, ...) remote_log::logc(component, contract::LogLevel::Warn, __VA_ARGS__)
#define LOGC_ERROR(component, ...) remote_log::logc(component, contract::LogLevel::Error, __VA_ARGS__)
