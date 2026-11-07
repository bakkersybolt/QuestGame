#pragma once

#include <stddef.h>

#include "device_config.h"
#include "messages.h"

// Connection to the broker with esp-mqtt (part of ESP-IDF): it reconnects by itself in its own task.
// The URI decides the transport: mqtt:// (local), mqtts:// (TLS) or wss:// (TLS over WebSockets, production
// behind Traefik on port 443). TLS checks the server against the Let's Encrypt roots in include/certs.h.
//
// On connect it publishes status "online" and info (firmware, board, ip, reset_reason; both retained) and
// subscribes to its cmd, mode, compass and log_chunk_ack topics. The broker publishes status "offline" when the device disappears
// (last will). `mode` and `compass` are retained: the device gets the last value after every (re)connect;
// maintain() hands them to their handlers in the main loop.
namespace mqtt_link {

/** Starts the client; call once, after wifi is connected. */
void begin(const DeviceConfig& cfg);
bool connected();
/** Milliseconds since the last connection was lost (or since begin() when never connected); 0 when connected. */
unsigned long disconnectedForMs();
/** Publishes on devices/<device_id>/<kind>; safe from any task. */
bool publish(const char* kind, const char* payload, int qos, bool retain);
/** Called from maintain() (main loop) with a valid mode (one of contract::MODE_*), also when it did not change. */
using ModeHandler = void (*)(const char* mode);
void onMode(ModeHandler handler);
/** Called from maintain() (main loop) with a valid message of the retained topic `compass`, also when unchanged. */
using CompassHandler = void (*)(const contract::CompassMessage& message);
void onCompass(CompassHandler handler);
/** Hands a received mode and compass message to their handlers; call from loop(). */
void maintain();
/** Takes the next received command (JSON) off the queue; false when there is none. */
bool popCommand(char* buf, size_t size, size_t& len);
/** Takes the next acknowledged log chunk (topic log_chunk_ack, already parsed) off its queue; false when none. */
bool popLogChunkAck(contract::LogChunkAck& out);
/** Uses another broker URI (found through discovery) and reconnects. */
void useBroker(const char* uri);
const char* brokerUri();

}  // namespace mqtt_link
