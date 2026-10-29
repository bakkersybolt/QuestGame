#include "boot_guard.h"

#include <Arduino.h>
#include <Preferences.h>
#include <esp_ota_ops.h>
#include <esp_system.h>
#include <string.h>

#include "contract.h"
#include "mqtt_link.h"
#include "remote_log.h"
#include "wifi_link.h"

#ifndef BOOT_GUARD_SELFTEST_FAIL
#define BOOT_GUARD_SELFTEST_FAIL 0
#endif

// The Arduino core approves a new OTA firmware right at the start unless this returns true (esp32-hal-misc.c,
// weak symbol). boot_guard approves it later itself.
extern "C" bool verifyRollbackLater() {
    return true;
}

namespace boot_guard {

namespace {
constexpr const char* NAMESPACE = "boot_guard";
constexpr const char* KEY_PENDING = "pending";  // label of the partition that is being checked
constexpr unsigned long MQTT_DEADLINE_MS = 120000;

const char* reason = contract::RESET_UNKNOWN;
bool checking = false;
bool wifiUp = false;
unsigned long wifiSince = 0;

const char* fromResetReason(esp_reset_reason_t value) {
    switch (value) {
        case ESP_RST_POWERON:
        case ESP_RST_EXT:  // reset button: switched on again by hand
            return contract::RESET_POWER_ON;
        case ESP_RST_SW:
            return contract::RESET_SOFTWARE;
        case ESP_RST_PANIC:
            return contract::RESET_PANIC;
        case ESP_RST_INT_WDT:
        case ESP_RST_TASK_WDT:
        case ESP_RST_WDT:
            return contract::RESET_WATCHDOG;
        case ESP_RST_BROWNOUT:
            return contract::RESET_BROWNOUT;
        case ESP_RST_DEEPSLEEP:
            return contract::RESET_DEEP_SLEEP;
        default:
            return contract::RESET_UNKNOWN;
    }
}

void writeMarker(const char* label) {
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, false)) {
        return;
    }
    if (label) {
        prefs.putString(KEY_PENDING, label);
    } else if (prefs.isKey(KEY_PENDING)) {
        prefs.remove(KEY_PENDING);
    }
    prefs.end();
}

void readMarker(char* dst, size_t size) {
    dst[0] = '\0';
    Preferences prefs;
    if (!prefs.begin(NAMESPACE, true)) {
        return;  // namespace does not exist yet: no marker
    }
    if (prefs.isKey(KEY_PENDING)) {
        prefs.getString(KEY_PENDING, dst, size);
    }
    prefs.end();
}

void rollBack() {
    LOG_ERROR("Nieuwe firmware %s: binnen %lu s na wifi geen goedkeuring, terug naar de vorige versie",
              FIRMWARE_VERSION, MQTT_DEADLINE_MS / 1000);
    Serial.flush();
    delay(100);  // give the log a moment to leave over MQTT; this happens once, right before a restart
    esp_err_t err = esp_ota_mark_app_invalid_rollback_and_reboot();
    // Only reached when there is no previous firmware to go back to (e.g. the first OTA after a USB flash failed)
    LOG_ERROR("Terugzetten niet mogelijk (%s): deze firmware blijft draaien", esp_err_to_name(err));
    checking = false;
    writeMarker(nullptr);
}
}  // namespace

void begin() {
    const esp_partition_t* running = esp_ota_get_running_partition();
    esp_ota_img_states_t state = ESP_OTA_IMG_UNDEFINED;
    bool hasState = running && esp_ota_get_state_partition(running, &state) == ESP_OK;

    char marker[17];
    readMarker(marker, sizeof(marker));
    bool rolledBack = marker[0] && running && strcmp(marker, running->label) != 0;

    reason = rolledBack ? contract::RESET_OTA_ROLLBACK : fromResetReason(esp_reset_reason());
    checking = hasState && state == ESP_OTA_IMG_PENDING_VERIFY;

    if (checking) {
        writeMarker(running->label);
        LOG_INFO("Nieuwe firmware %s op %s: wordt goedgekeurd zodra MQTT verbonden is", FIRMWARE_VERSION,
                 running->label);
        if (BOOT_GUARD_SELFTEST_FAIL) {
            LOG_WARN("Testbuild (BOOT_GUARD_SELFTEST_FAIL): deze firmware wordt nooit goedgekeurd");
        }
    } else if (marker[0]) {
        writeMarker(nullptr);
    }
    if (rolledBack) {
        LOG_WARN("Vorige update startte niet goed op (%s): teruggezet naar %s", marker, running->label);
    }
}

void maintain() {
    if (!checking) {
        return;
    }
    if (!BOOT_GUARD_SELFTEST_FAIL && mqtt_link::connected()) {
        esp_err_t err = esp_ota_mark_app_valid_cancel_rollback();
        checking = false;
        writeMarker(nullptr);
        if (err == ESP_OK) {
            LOG_INFO("Nieuwe firmware %s goedgekeurd", FIRMWARE_VERSION);
        } else {
            LOG_ERROR("Goedkeuren van de firmware mislukt (%s)", esp_err_to_name(err));
        }
        return;
    }
    // Only time with wifi counts: without wifi nothing is decided
    if (!wifi_link::connected()) {
        wifiUp = false;
        return;
    }
    if (!wifiUp) {
        wifiUp = true;
        wifiSince = millis();
    }
    if (millis() - wifiSince >= MQTT_DEADLINE_MS) {
        rollBack();
    }
}

const char* resetReason() {
    return reason;
}

}  // namespace boot_guard
