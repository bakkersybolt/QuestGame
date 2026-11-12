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
constexpr const char* KIND_COMPONENTS = "components";
constexpr const char* KIND_DIAG = "diag";
constexpr const char* KIND_MODE = "mode";  // backend -> device, retained: the device gets it after every connect
constexpr const char* KIND_COMPASS = "compass";  // backend -> device, retained; the device keeps the last one in NVS
constexpr const char* KIND_LOG_CHUNK = "log_chunk";          // device -> backend, QoS 1: one chunk of the log
constexpr const char* KIND_LOG_CHUNK_ACK = "log_chunk_ack";  // backend -> device, QoS 1: delete that chunk

// The continuous log (log_chunk): one chunk is at most a minute; at most LOG_CHUNK_WINDOW chunks unacknowledged
// ahead, resent after LOG_CHUNK_RESEND_AFTER_S seconds without an ack; one signals object every 10 s
constexpr int LOG_CHUNK_MAX_SECONDS = 60;
constexpr int LOG_CHUNK_WINDOW = 4;
constexpr int LOG_CHUNK_RESEND_AFTER_S = 30;
constexpr int LOG_SIGNAL_INTERVAL_S = 10;
constexpr int LOG_CHUNK_MAX_SIGNALS = 6;
constexpr int LOG_SESSION_ID_LENGTH = 8;  // lowercase hex, random at every boot
constexpr int LOG_SEQ_MAX = 2147483647;
// boot_epoch: unix seconds of the boot, only after NTP; 0 in LogChunk = null (a session without clock time)
constexpr int LOG_BOOT_EPOCH_MIN = 1700000000;
constexpr int LOG_BOOT_EPOCH_MAX = 2147483647;
// One character per second in activity, in the order of activity_codes: still, walk, run, unknown
constexpr const char* ACTIVITY_CODES = "swr-";
constexpr char ACTIVITY_STILL = 's';
constexpr char ACTIVITY_WALK = 'w';
constexpr char ACTIVITY_RUN = 'r';
constexpr char ACTIVITY_UNKNOWN = '-';
// Limits of the log keys (log_keys); a value outside its limits is left out of the chunk
constexpr int LOG_STEPS_MIN = 0;
constexpr int LOG_STEPS_MAX = 15;
constexpr int LOG_GPS_SATS_MIN = 0;
constexpr int LOG_GPS_SATS_MAX = 50;
constexpr int LOG_TEMP_C_MIN = -40;
constexpr int LOG_TEMP_C_MAX = 85;
constexpr int LOG_HUMIDITY_MIN = 0;
constexpr int LOG_HUMIDITY_MAX = 100;
constexpr int LOG_WIFI_RSSI_MIN = -127;
constexpr int LOG_WIFI_RSSI_MAX = -1;
constexpr int LOG_BATTERY_PCT_MIN = 0;
constexpr int LOG_BATTERY_PCT_MAX = 100;
constexpr int LOG_TARGET_DISTANCE_M_MIN = 0;
constexpr int LOG_TARGET_DISTANCE_M_MAX = 100000;

// State of the communicator for its head and voice, in the order of modes; without a stored value: unlinked
constexpr const char* MODE_UNLINKED = "unlinked";      // not linked to a player: head blinks red
constexpr const char* MODE_LOW_ENERGY = "low_energy";  // linked, low energy: head calm grey
constexpr const char* MODE_CONNECTED = "connected";    // linked with enough energy (later): head soft white

// What the led ring shows as a compass needle, in the order of compass_modes; without a stored value: off
constexpr const char* COMPASS_MODE_OFF = "off";        // no compass: the head as with mode
constexpr const char* COMPASS_MODE_NORTH = "north";    // ice blue led(s) towards geographic north
constexpr const char* COMPASS_MODE_TARGET = "target";  // gold led(s) towards the target, green within radius_m
// Arrival radius of a target in metres (compass_radius_m)
constexpr int COMPASS_RADIUS_M_MIN = 5;
constexpr int COMPASS_RADIUS_M_MAX = 30;

constexpr const char* STATE_ONLINE = "online";
constexpr const char* STATE_OFFLINE = "offline";

// Parts of the controller (components message), in the order of component_ids
constexpr const char* COMPONENT_IMU = "imu";
constexpr const char* COMPONENT_COMPASS = "compass";
constexpr const char* COMPONENT_CLIMATE = "climate";
constexpr const char* COMPONENT_GPS = "gps";
constexpr const char* COMPONENT_BATTERY = "battery";
constexpr const char* COMPONENT_CAMERA = "camera";
constexpr const char* COMPONENT_STORAGE = "storage";
constexpr const char* COMPONENT_MICROPHONE = "microphone";
constexpr const char* COMPONENT_SPEAKER = "speaker";
constexpr const char* COMPONENT_LED_RING = "led_ring";
constexpr const char* COMPONENT_KEYPAD = "keypad";
constexpr const char* COMPONENT_BUTTON = "button";

// State of a part
constexpr const char* COMP_STATE_OK = "ok";                // found and working
constexpr const char* COMP_STATE_MISSING = "missing";      // not found
constexpr const char* COMP_STATE_ERROR = "error";          // found, but starting or measuring failed
constexpr const char* COMP_STATE_UNCHECKED = "unchecked";  // cannot check itself (output or button)
constexpr const char* COMP_STATE_DISABLED = "disabled";    // turned off in the firmware (build flag)

// Telemetry keys of the parts, in the order of measurements
constexpr const char* MEASURE_TEMP_C = "temp_c";
constexpr const char* MEASURE_HUMIDITY = "humidity";
constexpr const char* MEASURE_BATTERY_PCT = "battery_pct";
constexpr const char* MEASURE_BATTERY_V = "battery_v";
constexpr const char* MEASURE_GPS_SATS = "gps_sats";
constexpr const char* MEASURE_STEPS = "steps";
constexpr const char* MEASURE_ACCEL_G = "accel_g";
constexpr const char* MEASURE_HEADING_DEG = "heading_deg";
constexpr const char* MEASURE_MIC_DB = "mic_db";
constexpr const char* MEASURE_KEYPAD_KEY = "keypad_key";
constexpr const char* MEASURE_KEYPAD_MV = "keypad_mv";
constexpr const char* MEASURE_BUTTON_PRESSED = "button_pressed";
// Only in compass mode target with a GPS fix; the position itself never leaves the device (privacy)
constexpr const char* MEASURE_TARGET_DISTANCE_M = "target_distance_m";
constexpr const char* MEASURE_TARGET_BEARING_DEG = "target_bearing_deg";
// Diagnosis of the compass, only in the live stream: the calibrated field in the own axes of the LIS3MDL (before
// MAG_AXES), the acceleration (m/s2) and the tilt against the aligned "up"
constexpr const char* MEASURE_MAG_X_UT = "mag_x_ut";
constexpr const char* MEASURE_MAG_Y_UT = "mag_y_ut";
constexpr const char* MEASURE_MAG_Z_UT = "mag_z_ut";
constexpr const char* MEASURE_ACC_X = "acc_x";
constexpr const char* MEASURE_ACC_Y = "acc_y";
constexpr const char* MEASURE_ACC_Z = "acc_z";
constexpr const char* MEASURE_TILT_DEG = "tilt_deg";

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
constexpr const char* CMD_TEST_LED_RING = "test_led_ring";
constexpr int TEST_LED_RING_SECONDS_MIN = 1;
constexpr int TEST_LED_RING_SECONDS_MAX = 10;
constexpr int TEST_LED_RING_SECONDS_DEFAULT = 3;
constexpr const char* CMD_TEST_SPEAKER = "test_speaker";
constexpr int TEST_SPEAKER_SECONDS_MIN = 1;
constexpr int TEST_SPEAKER_SECONDS_MAX = 3;
constexpr int TEST_SPEAKER_SECONDS_DEFAULT = 1;
constexpr const char* CMD_TEST_GPS = "test_gps";
constexpr int TEST_GPS_MINUTES_MIN = 0;  // 0 stops a running test
constexpr int TEST_GPS_MINUTES_MAX = 60;
constexpr int TEST_GPS_MINUTES_DEFAULT = 15;
constexpr const char* CMD_DIAG = "diag";
constexpr int DIAG_SECONDS_MIN = 0;  // 0 stops the diagnosis of that part
constexpr int DIAG_SECONDS_MAX = 600;
constexpr int DIAG_SECONDS_DEFAULT = 120;

// Parts that can send a diag message, in the order of diag_components
constexpr const char* DIAG_COMPONENT_GPS = "gps";
constexpr const char* DIAG_COMPONENT_MICROPHONE = "microphone";

// Fixed sentences (phrases), in the order of the contract; the WAV file is /phrases/<key>.wav on LittleFS
constexpr const char* PHRASE_NOT_CONNECTED_LOG_IN = "not_connected_log_in";
constexpr const char* PHRASE_CONNECTED_LOW_ENERGY = "connected_low_energy";

constexpr const char* CMD_PLAY_PHRASE = "play_phrase";

constexpr const char* CMD_CALIBRATE_COMPASS = "calibrate_compass";
constexpr int CALIBRATE_COMPASS_SECONDS_MIN = 10;
constexpr int CALIBRATE_COMPASS_SECONDS_MAX = 60;
constexpr int CALIBRATE_COMPASS_SECONDS_DEFAULT = 20;

constexpr const char* CMD_SIGNAL = "signal";
// One-off light pattern in the head: contact flashes 4x in the colour of a guardian
constexpr const char* SIGNAL_PATTERN_CONTACT = "contact";
// Guardian colours, in the order of the contract
constexpr const char* SIGNAL_COLOR_FIRE = "fire";
constexpr const char* SIGNAL_COLOR_WIND = "wind";
constexpr const char* SIGNAL_COLOR_ICE = "ice";
constexpr const char* SIGNAL_COLOR_WATER = "water";

constexpr const char* CMD_ALIGN_RING = "align_ring";
// Steps of align_ring, in the order of the contract
constexpr const char* ALIGN_RING_STEP_START = "start";      // led 0 lights up (the firmware cancels after 120 s)
constexpr const char* ALIGN_RING_STEP_CONFIRM = "confirm";  // stores the alignment
constexpr const char* ALIGN_RING_STEP_CANCEL = "cancel";    // stops without storing

// Error codes in an ack
constexpr const char* ERROR_UNKNOWN_COMMAND = "unknown_command";
constexpr const char* ERROR_INVALID_ARGS = "invalid_args";
constexpr const char* ERROR_UNSUPPORTED_VERSION = "unsupported_version";
constexpr const char* ERROR_BUSY = "busy";  // e.g. live while an OTA update runs
constexpr const char* ERROR_SENSOR_UNAVAILABLE = "sensor_unavailable";  // the part of a test command did not start
constexpr const char* ERROR_NOT_FOUND = "not_found";  // play_phrase: the WAV file is not on the device
constexpr const char* ERROR_STORAGE_FULL = "storage_full";  // the log store is full: logging stops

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
