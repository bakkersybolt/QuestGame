#pragma once

// Wifi without blocking: begin() starts, maintain() from loop() reconnects with a growing pause.
namespace wifi_link {

void begin(const char* ssid, const char* password, const char* hostname);
void maintain();
bool connected();
/** Signal strength in dBm (0 when not connected). */
int rssi();

}  // namespace wifi_link
