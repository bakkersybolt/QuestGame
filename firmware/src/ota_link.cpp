#include "ota_link.h"

#include <Arduino.h>
#include <ArduinoOTA.h>
#include <ESPmDNS.h>

#include "live_stream.h"
#include "remote_log.h"
#include "status_led.h"
#include "wifi_link.h"

#ifndef MQTT_DISCOVERY
#define MQTT_DISCOVERY 0
#endif

namespace ota_link {

namespace {
constexpr uint16_t OTA_PORT = 3232;  // the espota default

const DeviceConfig* config = nullptr;
bool started = false;
bool otaOn = false;
bool mdnsOn = false;
volatile bool isUpdating = false;
int lastDecile = -1;

const char* errorName(ota_error_t error) {
    switch (error) {
        case OTA_AUTH_ERROR:
            return "wachtwoord onjuist";
        case OTA_BEGIN_ERROR:
            return "start mislukt (past de firmware?)";
        case OTA_CONNECT_ERROR:
            return "geen verbinding met de laptop";
        case OTA_RECEIVE_ERROR:
            return "ontvangen mislukt";
        case OTA_END_ERROR:
            return "afronden mislukt (controlegetal?)";
        default:
            return "onbekende fout";
    }
}

void startOta() {
    ArduinoOTA.setHostname(config->deviceId);
    ArduinoOTA.setPort(OTA_PORT);
    ArduinoOTA.setPassword(config->otaPassword);  // stored as an MD5 hash; never logged
    ArduinoOTA.setMdnsEnabled(false);             // mDNS is started in this module (startMdns)
    ArduinoOTA.onStart([]() {
        isUpdating = true;
        lastDecile = -1;
        live_stream::pause();
        status_led::setMode(status_led::Mode::Updating);
        LOG_INFO("OTA-update gestart");
    });
    ArduinoOTA.onProgress([](unsigned int done, unsigned int total) {
        status_led::update();  // loop() is blocked during the upload
        int decile = total ? static_cast<int>((static_cast<uint64_t>(done) * 10) / total) : 0;
        if (decile != lastDecile) {
            lastDecile = decile;
            LOG_INFO("OTA-update %d%%", decile * 10);
        }
    });
    ArduinoOTA.onEnd([]() {
        LOG_INFO("OTA-update ontvangen, herstarten met de nieuwe firmware");
        Serial.flush();
    });
    ArduinoOTA.onError([](ota_error_t error) {
        isUpdating = false;
        live_stream::resume();
        LOG_ERROR("OTA-update mislukt: %s", errorName(error));
    });
    ArduinoOTA.begin();
    otaOn = true;
    if (mdnsOn) {
        MDNS.enableArduino(OTA_PORT, true);  // announces _arduino._tcp, as ArduinoOTA would itself
    }
    LOG_INFO("OTA klaar op %s.local", config->deviceId);
}

void startMdns() {
    mdnsOn = MDNS.begin(config->deviceId);
    if (!mdnsOn) {
        LOG_WARN("mDNS niet gestart: %s.local is niet vindbaar", config->deviceId);
    }
}
}  // namespace

void begin(const DeviceConfig& cfg) {
    config = &cfg;
}

void maintain() {
    if (!config) {
        return;
    }
    if (!started) {
        if (!wifi_link::connected()) {
            return;
        }
        started = true;
        bool hasPassword = config->otaPassword[0] != '\0';
        if (hasPassword || MQTT_DISCOVERY) {
            startMdns();
        }
        if (hasPassword) {
            startOta();
        } else {
            LOG_WARN("Geen OTA-wachtwoord ingesteld: bijwerken via het netwerk staat uit "
                     "(zet OTA_PASSWORD in .env en draai provision_device.py opnieuw)");
        }
    }
    if (otaOn) {
        ArduinoOTA.handle();
    }
}

bool updating() {
    return isUpdating;
}

bool mdnsReady() {
    return mdnsOn;
}

}  // namespace ota_link
