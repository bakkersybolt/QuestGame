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

constexpr const char* STATE_ONLINE = "online";
constexpr const char* STATE_OFFLINE = "offline";

// Commands
constexpr const char* CMD_BLINK = "blink";
constexpr int BLINK_TIMES_MIN = 1;
constexpr int BLINK_TIMES_MAX = 20;
constexpr int BLINK_TIMES_DEFAULT = 3;

// Error codes in an ack
constexpr const char* ERROR_UNKNOWN_COMMAND = "unknown_command";
constexpr const char* ERROR_INVALID_ARGS = "invalid_args";
constexpr const char* ERROR_UNSUPPORTED_VERSION = "unsupported_version";

enum class LogLevel { Debug = 0, Info = 1, Warn = 2, Error = 3 };

constexpr const char* LOG_LEVEL_NAMES[] = {"debug", "info", "warn", "error"};

}  // namespace contract
