#include "wifi_link.h"

#include <WiFi.h>

#include "remote_log.h"

namespace wifi_link {

namespace {
const char* ssid_ = nullptr;
const char* password_ = nullptr;
bool wasConnected = false;
unsigned long lastAttempt = 0;
unsigned long retryInterval = 5000;
constexpr unsigned long RETRY_MAX_MS = 60000;
}  // namespace

void begin(const char* ssid, const char* password, const char* hostname) {
    ssid_ = ssid;
    password_ = password;
    WiFi.mode(WIFI_STA);
    WiFi.setHostname(hostname);
    WiFi.setAutoReconnect(true);
    WiFi.begin(ssid_, password_);
    lastAttempt = millis();
    LOG_INFO("WiFi verbinden met '%s'...", ssid_);
}

void maintain() {
    bool now = connected();
    if (now && !wasConnected) {
        LOG_INFO("WiFi verbonden, IP %s, signaal %d dBm", WiFi.localIP().toString().c_str(), WiFi.RSSI());
        retryInterval = 5000;
    } else if (!now && wasConnected) {
        LOG_WARN("WiFi verbinding verbroken");
        lastAttempt = millis();
    } else if (!now && millis() - lastAttempt >= retryInterval) {
        LOG_WARN("WiFi nog niet verbonden (status %d), nieuwe poging", WiFi.status());
        WiFi.disconnect();
        WiFi.begin(ssid_, password_);
        lastAttempt = millis();
        retryInterval = min(retryInterval * 2, RETRY_MAX_MS);
    }
    wasConnected = now;
}

bool connected() {
    return WiFi.status() == WL_CONNECTED;
}

int rssi() {
    return connected() ? WiFi.RSSI() : 0;
}

}  // namespace wifi_link
