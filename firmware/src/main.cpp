// Firmware of this app: connects to the broker of the backend and talks the contract in contract/messages.json.
// Structure (one module per task, all without blocking):
//   config_store      settings in NVS        serial_console    provisioning over USB
//   wifi_link         wifi                   ble_provisioning  provisioning over BLE (off by default)
//   mqtt_link         broker connection      broker_discovery  find the dev broker via mDNS (env:dev)
//   commands          cmd -> action + ack    status_led        led as status indicator
//   remote_log        logs to USB and MQTT   lib/contract      messages (tested natively)
//   live_stream       live measurements      time_sync         clock via NTP
//   ota_link          OTA + mDNS             boot_guard        rollback of a bad update, reset reason
//   components        state of every part    pins.h            pins and I2C addresses (aansluitschema.md)
//   sensors           I2C sensors + camera   inputs            thumb button and keypad
//   audio             microphone + speaker   led_ring          SK6812 ring
//   storage           microSD                gps_test          satellite test on the led ring
//   diag              diagnosis per part     lib/nmea          NMEA sentences without position
//   head              led ring follows mode  voice             phrases (WAV on LittleFS), lib/wav
//   compass           needle on the ring     lib/compass       calibration, heading, geo, ring pattern
//   flash_fs          LittleFS (voice, log)  log_store         continuous log on flash, lib/activity
//   log_sync          log chunks + acks      lib/log_format    chunk, record, index (tested natively)
#include <Arduino.h>

#include "audio.h"
#include "ble_provisioning.h"
#include "boot_guard.h"
#include "broker_discovery.h"
#include "commands.h"
#include "compass.h"
#include "components.h"
#include "config_store.h"
#include "diag.h"
#include "flash_fs.h"
#include "gps_test.h"
#include "head.h"
#include "inputs.h"
#include "led_ring.h"
#include "live_stream.h"
#include "log_store.h"
#include "log_sync.h"
#include "messages.h"
#include "mqtt_link.h"
#include "ota_link.h"
#include "remote_log.h"
#include "sensors.h"
#include "serial_console.h"
#include "status_led.h"
#include "storage.h"
#include "time_sync.h"
#include "voice.h"
#include "wifi_link.h"

#ifndef BLE_PROVISIONING
#define BLE_PROVISIONING 0
#endif
#ifndef TELEMETRY_INTERVAL_MS
#define TELEMETRY_INTERVAL_MS 10000
#endif

namespace {

DeviceConfig config;
bool configured = false;
bool mqttStarted = false;
unsigned long lastTelemetry = 0;
bool inputChanged = false;

// What the voice did at power-on; logged once over MQTT after the first connection (logs before go to USB only)
const char* bootPhrase = nullptr;
bool bootPhraseOk = false;
bool bootLogged = false;

// The mode of the communicator (retained topic `mode`): the head follows it, and the voice speaks on a change.
// The same value again (retained, after every reconnect) changes nothing and stays silent.
void onMode(const char* mode) {
    head::Mode before = head::mode();
    if (!head::setMode(mode)) {
        LOG_INFO("mode=%s (ongewijzigd, geen stem)", mode);
        return;
    }
    const char* phrase = head::changePhrase(before, head::mode());
    LOG_INFO("mode=%s (was %s)%s%s", mode, head::name(before), phrase ? ", stem " : "", phrase ? phrase : "");
    if (phrase) {
        voice::play(phrase);
    }
}
// A press is sent at once, but at most this often (a held key or bouncing must not flood the broker)
constexpr unsigned long INPUT_TELEMETRY_GAP_MS = 250;

void sendTelemetry() {
    contract::Measurement items[20];
    size_t n = 0;
    items[n++] = {"heap", static_cast<double>(ESP.getFreeHeap())};
    items[n++] = {"rssi", static_cast<double>(wifi_link::rssi())};
    items[n++] = {"psram_free", static_cast<double>(ESP.getFreePsram())};
    n += sensors::measurements(items + n, 20 - n);
    n += audio::measurements(items + n, 20 - n);
    n += inputs::measurements(items + n, 20 - n);
    contract::Flag flags[] = {{contract::MEASURE_BUTTON_PRESSED, inputs::buttonPressed()}};
    char payload[640];
    if (contract::buildTelemetryWithFlags(payload, sizeof(payload), millis(), items, n, flags, 1)) {
        mqtt_link::publish(contract::KIND_TELEMETRY, payload, 0, false);
    } else {
        LOG_ERROR("telemetrie past niet in de buffer");
    }
}

}  // namespace

void setup() {
    // The USB CDC of the S3 keeps only 256 received bytes by default: a provisioning message is longer
    Serial.setRxBufferSize(1024);
    Serial.begin(115200);
    delay(200);
    status_led::begin();

    Serial.println();
    Serial.printf("=== %s firmware %s (%s) ===\n", APP_NAME, FIRMWARE_VERSION, BOARD_NAME);
    boot_guard::begin();
    Serial.printf("Opstartreden: %s\n", boot_guard::resetReason());

    // The parts work without wifi too (a round outside); their state goes out once connected.
    // The compass first: its stored calibration decides the detail of the part `compass` in sensors::begin()
    compass::begin();
    sensors::begin();
    inputs::begin();
    audio::begin();
    led_ring::begin();
    storage::begin();
    // LittleFS once, read and write: the voice reads its phrases, the log keeps its chunks (also without wifi)
    flash_fs::begin();
    log_store::begin();
    // The head shows the stored mode and the voice speaks at once, also without wifi
    head::begin();
    voice::begin();
    bootPhrase = head::bootPhrase(head::mode());
    if (bootPhrase) {
        bootPhraseOk = voice::play(bootPhrase);
    }

    configured = config_store::load(config);
    if (!configured) {
        status_led::setMode(status_led::Mode::WaitingForSetup);
        LOG_WARN("Nog niet ingesteld: wacht op tools/provision_device.py (USB)%s",
                 BLE_PROVISIONING ? " of BLE" : "");
        ble_provisioning::begin();
        return;
    }

    LOG_INFO("Apparaat '%s', broker %s", config.deviceId, config.mqttUri);
    status_led::setMode(status_led::Mode::Connecting);
    wifi_link::begin(config.wifiSsid, config.wifiPassword, config.deviceId);
    ota_link::begin(config);
}

void loop() {
    serial_console::maintain(config);
    status_led::update();
    sensors::maintain();
    bool pressedBefore = inputs::buttonPressed();
    if (inputs::maintain()) {
        inputChanged = true;
        if (!pressedBefore && inputs::buttonPressed() && gps_test::active()) {
            gps_test::stop("duimknop");
        }
    }
    gps_test::maintain();
    audio::maintain();
    voice::maintain();
    led_ring::maintain();
    compass::maintain();  // before the head: it decides who gets the ring
    head::maintain();
    storage::maintain();
    log_store::maintain();  // logs as long as it is on, also when not configured or without wifi

    if (!configured) {
        ble_provisioning::maintain();
        return;
    }

    wifi_link::maintain();
    if (wifi_link::connected() && !mqttStarted) {
        mqtt_link::onMode(onMode);
        mqtt_link::onCompass(compass::onMessage);
        mqtt_link::begin(config);
        mqttStarted = true;
    }
    mqtt_link::maintain();
    time_sync::maintain();
    ota_link::maintain();  // an incoming update runs inside this call (blocks until done or failed)
    broker_discovery::maintain(config);
    boot_guard::maintain();

    status_led::setMode(mqtt_link::connected() ? status_led::Mode::Connected : status_led::Mode::Connecting);
    if (!bootLogged && mqtt_link::connected()) {
        bootLogged = true;
        if (bootPhrase) {
            LOG_INFO("Opstart in %s: stem %s %s", head::name(head::mode()), bootPhrase,
                     bootPhraseOk ? "afgespeeld" : "niet gevonden (piep)");
        } else {
            LOG_INFO("Opstart in %s: geen stem", head::name(head::mode()));
        }
        LOG_INFO("Log: sessie %s, %lu stukken wachten op versturen%s", log_store::sessionId(),
                 static_cast<unsigned long>(log_store::pending()), log_store::full() ? " (storage_full)" : "");
    }

    char command[512];
    size_t len = 0;
    while (mqtt_link::popCommand(command, sizeof(command), len)) {
        commands::handle(command, len);
    }
    log_sync::maintain();
    live_stream::maintain();
    diag::maintain();
    components::maintain();

    unsigned long sinceTelemetry = millis() - lastTelemetry;
    if (mqtt_link::connected() && (sinceTelemetry >= TELEMETRY_INTERVAL_MS ||
                                   (inputChanged && sinceTelemetry >= INPUT_TELEMETRY_GAP_MS))) {
        lastTelemetry = millis();
        inputChanged = false;
        sendTelemetry();
    }

    delay(5);  // let the idle task run; everything else is timer based
}
