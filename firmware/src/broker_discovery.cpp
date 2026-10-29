#include "broker_discovery.h"

#include <Arduino.h>

#ifndef MQTT_DISCOVERY
#define MQTT_DISCOVERY 0
#endif

#if MQTT_DISCOVERY
#include <ESPmDNS.h>
#include <string.h>

#include "config_store.h"
#include "mqtt_link.h"
#include "ota_link.h"
#include "remote_log.h"
#include "wifi_link.h"
#endif

namespace broker_discovery {

#if MQTT_DISCOVERY
namespace {
constexpr unsigned long SEARCH_AFTER_MS = 20000;
constexpr unsigned long SEARCH_INTERVAL_MS = 60000;
unsigned long lastSearch = 0;
}  // namespace

void maintain(DeviceConfig& cfg) {
    if (!wifi_link::connected() || mqtt_link::connected()) {
        return;
    }
    if (strncmp(mqtt_link::brokerUri(), "mqtt://", 7) != 0) {
        return;  // only plain local brokers; TLS brokers have a fixed name
    }
    if (mqtt_link::disconnectedForMs() < SEARCH_AFTER_MS || (lastSearch && millis() - lastSearch < SEARCH_INTERVAL_MS)) {
        return;
    }
    lastSearch = millis();
    if (!ota_link::mdnsReady()) {
        LOG_WARN("Broker niet bereikbaar en mDNS draait niet: zoeken overgeslagen");
        return;  // mDNS is started in one place, by ota_link
    }

    LOG_INFO("Broker niet bereikbaar, zoeken via mDNS naar app '%s'...", APP_SLUG);
    int found = MDNS.queryService("mqtt", "tcp");
    for (int i = 0; i < found; i++) {
        if (MDNS.txt(i, "app") != APP_SLUG) {
            continue;
        }
        char uri[sizeof(cfg.mqttUri)];
        snprintf(uri, sizeof(uri), "mqtt://%s:%u", MDNS.IP(i).toString().c_str(), MDNS.port(i));
        if (strcmp(uri, cfg.mqttUri) != 0) {
            LOG_INFO("Broker gevonden op %s, opgeslagen", uri);
            strcpy(cfg.mqttUri, uri);
            config_store::save(cfg);
        }
        mqtt_link::useBroker(uri);
        return;
    }
    LOG_WARN("Geen broker van '%s' gevonden; draait appcreator dev?", APP_SLUG);
}
#else
void maintain(DeviceConfig&) {}
#endif

}  // namespace broker_discovery
