#pragma once

// The contract between firmware and backend, the C++ side of contract/messages.json.
// Change it only together with the backend (backend/app/iot/contract.py) and tools/: skill `device-koppeling`.
// backend/tests/test_contract.py checks that the constants below match contract/messages.json.

namespace contract {

constexpr int VERSION = 1;

// Topics: devices/<device_id>/<kind>
constexpr const char* TOPIC_PREFIX = "devices";
constexpr const char* KIND_TELEMETRY = "telemetry";
constexpr const char* KIND_STATUS = "status";
constexpr const char* KIND_INFO = "info";
constexpr const char* KIND_LOG = "log";
constexpr const char* KIND_ACK = "ack";
constexpr const char* KIND_CMD = "cmd";
constexpr const char* KIND_LIVE = "live";

constexpr const char* STATE_ONLINE = "online";
constexpr const char* STATE_OFFLINE = "offline";

// Commands
constexpr const char* CMD_BLINK = "blink";
constexpr int BLINK_TIMES_MIN = 1;
constexpr int BLINK_TIMES_MAX = 20;
constexpr int BLINK_TIMES_DEFAULT = 3;
constexpr const char* CMD_PING = "ping";
constexpr const char* CMD_LIVE = "live";
constexpr int LIVE_SECONDS_MIN = 0;  // 0 stops a running live stream
constexpr int LIVE_SECONDS_MAX = 300;
constexpr int LIVE_SECONDS_DEFAULT = 60;
constexpr int LIVE_RATE_HZ_MIN = 1;
constexpr int LIVE_RATE_HZ_MAX = 10;
constexpr int LIVE_RATE_HZ_DEFAULT = 5;

// Error codes in an ack
constexpr const char* ERROR_UNKNOWN_COMMAND = "unknown_command";
constexpr const char* ERROR_INVALID_ARGS = "invalid_args";
constexpr const char* ERROR_UNSUPPORTED_VERSION = "unsupported_version";
constexpr const char* ERROR_BUSY = "busy";  // e.g. live while an OTA update runs

// Reason of the previous start, in info.reset_reason (optional field)
constexpr const char* RESET_POWER_ON = "power_on";
constexpr const char* RESET_SOFTWARE = "software";
constexpr const char* RESET_PANIC = "panic";
constexpr const char* RESET_WATCHDOG = "watchdog";
constexpr const char* RESET_BROWNOUT = "brownout";
constexpr const char* RESET_DEEP_SLEEP = "deep_sleep";
constexpr const char* RESET_OTA_ROLLBACK = "ota_rollback";
constexpr const char* RESET_UNKNOWN = "unknown";

enum class LogLevel { Debug = 0, Info = 1, Warn = 2, Error = 3 };

constexpr const char* LOG_LEVEL_NAMES[] = {"debug", "info", "warn", "error"};

}  // namespace contract
