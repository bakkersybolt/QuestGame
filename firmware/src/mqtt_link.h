#pragma once

#include <stddef.h>

#include "device_config.h"

// Connection to the broker with esp-mqtt (part of ESP-IDF): it reconnects by itself in its own task.
// The URI decides the transport: mqtt:// (local), mqtts:// (TLS) or wss:// (TLS over WebSockets, production
// behind Traefik on port 443). TLS checks the server against the Let's Encrypt roots in include/certs.h.
//
// On connect it publishes status "online" and info (firmware, board, ip, reset_reason; both retained) and
// subscribes to its cmd topic. The broker
// publishes status "offline" when the device disappears (last will).
namespace mqtt_link {

/** Starts the client; call once, after wifi is connected. */
void begin(const DeviceConfig& cfg);
bool connected();
/** Milliseconds since the last connection was lost (or since begin() when never connected); 0 when connected. */
unsigned long disconnectedForMs();
/** Publishes on devices/<device_id>/<kind>; safe from any task. */
bool publish(const char* kind, const char* payload, int qos, bool retain);
/** Takes the next received command (JSON) off the queue; false when there is none. */
bool popCommand(char* buf, size_t size, size_t& len);
/** Uses another broker URI (found through discovery) and reconnects. */
void useBroker(const char* uri);
const char* brokerUri();

}  // namespace mqtt_link
