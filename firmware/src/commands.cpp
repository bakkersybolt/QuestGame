#include "commands.h"

#include <string.h>

#include "messages.h"
#include "mqtt_link.h"
#include "remote_log.h"
#include "status_led.h"

namespace commands {

namespace {
void ack(const char* id, bool ok, const char* error) {
    char payload[160];
    if (id[0] && contract::buildAck(payload, sizeof(payload), id, ok, error)) {
        mqtt_link::publish(contract::KIND_ACK, payload, 1, false);
    }
}
}  // namespace

void handle(const char* json, size_t len) {
    contract::Command cmd;
    contract::ParseResult result = contract::parseCommand(json, len, cmd);
    if (result != contract::ParseResult::Ok) {
        LOG_WARN("Commando '%s' geweigerd: %s", cmd.name, contract::errorCode(result));
        ack(cmd.id, false, contract::errorCode(result));
        return;
    }

    if (strcmp(cmd.name, contract::CMD_BLINK) == 0) {
        status_led::blink(cmd.blinkTimes);
        LOG_INFO("Commando blink: %d keer knipperen", cmd.blinkTimes);
    } else if (strcmp(cmd.name, contract::CMD_PING) == 0) {
        // Nothing to do: the ack below is the answer, the backend measures the round trip
    } else if (strcmp(cmd.name, contract::CMD_LIVE) == 0) {
        // Placeholder until the live_stream module exists (sprint 4, track A): acknowledged, no data yet
        LOG_INFO("Commando live (%d s, %d Hz): nog niet gebouwd", cmd.liveSeconds, cmd.liveRateHz);
    }
    ack(cmd.id, true, nullptr);
}

}  // namespace commands
