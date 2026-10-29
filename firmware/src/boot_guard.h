#pragma once

// Rollback after an OTA update. The framework normally approves a new firmware as soon as it starts; boot_guard
// takes that over (verifyRollbackLater) and decides itself:
//   - a new firmware (state ESP_OTA_IMG_PENDING_VERIFY) is approved once MQTT is connected;
//   - with wifi but no MQTT within 120 s, it is marked invalid and the previous firmware starts again;
//   - without wifi nothing is decided (a new firmware is not to blame for a router that is off);
//   - BOOT_GUARD_SELFTEST_FAIL=1 (test build) never approves, so the rollback can be tested.
// A reset during the check (crash, power) also rolls back: the bootloader does that on its own.
//
// The reason of the previous start (esp_reset_reason, or ota_rollback via a marker in NVS) goes into the
// info message (reset_reason).
namespace boot_guard {

/** Call first in setup(): reads the reset reason and the rollback marker. */
void begin();
/** Call from loop(): approves or rolls back a new firmware. */
void maintain();
/** One of contract::RESET_*; a static string, safe to read from any task. */
const char* resetReason();

}  // namespace boot_guard
