#pragma once

#include "device_config.h"

// Development only (MQTT_DISCOVERY=1 in env:dev): when the stored broker is unreachable, look for the broker of
// this app on the local network. `appcreator dev` announces it over mDNS as _mqtt._tcp with TXT app=<APP_SLUG>,
// so a laptop with a new IP address needs no new provisioning. Production (wss://) never searches.
// The mDNS responder itself is started by ota_link (one place); this module only queries.
namespace broker_discovery {

/** Call from loop(); searches at most once a minute while MQTT is down, and stores a found broker. */
void maintain(DeviceConfig& cfg);

}  // namespace broker_discovery
