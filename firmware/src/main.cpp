// Firmware of this app: connects to the broker of the backend and talks the contract in contract/messages.json.
// Structure (one module per task, all without blocking):
//   config_store      settings in NVS        serial_console    provisioning over USB
//   wifi_link         wifi                   ble_provisioning  provisioning over BLE (off by default)
//   mqtt_link         broker connection      broker_discovery  find the dev broker via mDNS (env:dev)
//   commands          cmd -> action + ack    status_led        led as status indicator
//   remote_log        logs to USB and MQTT   lib/contract      messages (tested natively)
//   live_stream       live measurements      time_sync         clock via NTP
//   ota_link          OTA + mDNS             boot_guard        rollback of a bad update, reset reason
#include <Arduino.h>

#include "ble_provisioning.h"
#include "boot_guard.h"
#include "broker_discovery.h"
#include "commands.h"
#include "config_store.h"
#include "live_stream.h"
#include "messages.h"
#include "mqtt_link.h"
#include "ota_link.h"
#include "remote_log.h"
#include "serial_console.h"
#include "status_led.h"
#include "time_sync.h"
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

void sendTelemetry() {
    // Example measurements; replace them with the sensors from the design (.docs/ontwerp/)
    contract::Measurement items[] = {
        {"heap", static_cast<double>(ESP.getFreeHeap())},
        {"rssi", static_cast<double>(wifi_link::rssi())},
        {"psram_free", static_cast<double>(ESP.getFreePsram())},
    };
    char payload[256];
    if (contract::buildTelemetry(payload, sizeof(payload), millis(), items, sizeof(items) / sizeof(items[0]))) {
        mqtt_link::publish(contract::KIND_TELEMETRY, payload, 0, false);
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

    if (!configured) {
        ble_provisioning::maintain();
        return;
    }

    wifi_link::maintain();
    if (wifi_link::connected() && !mqttStarted) {
        mqtt_link::begin(config);
        mqttStarted = true;
    }
    time_sync::maintain();
    ota_link::maintain();  // an incoming update runs inside this call (blocks until done or failed)
    broker_discovery::maintain(config);
    boot_guard::maintain();

    status_led::setMode(mqtt_link::connected() ? status_led::Mode::Connected : status_led::Mode::Connecting);

    char command[512];
    size_t len = 0;
    while (mqtt_link::popCommand(command, sizeof(command), len)) {
        commands::handle(command, len);
    }
    live_stream::maintain();

    if (mqtt_link::connected() && millis() - lastTelemetry >= TELEMETRY_INTERVAL_MS) {
        lastTelemetry = millis();
        sendTelemetry();
    }

    delay(5);  // let the idle task run; everything else is timer based
}
