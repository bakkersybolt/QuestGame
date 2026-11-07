#include "commands.h"

#include <stdio.h>
#include <string.h>

#include "audio.h"
#include "compass.h"
#include "diag.h"
#include "gps_test.h"
#include "led_ring.h"
#include "live_stream.h"
#include "messages.h"
#include "mqtt_link.h"
#include "ota_link.h"
#include "remote_log.h"
#include "status_led.h"
#include "voice.h"

namespace commands {

namespace {
char lastPhraseId[sizeof(contract::Command::id)] = "";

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
        if (ota_link::updating()) {
            LOG_WARN("Commando live geweigerd: bezig met bijwerken");
            ack(cmd.id, false, contract::ERROR_BUSY);
            return;
        }
        live_stream::start(cmd.liveSeconds, cmd.liveRateHz);
    } else if (strcmp(cmd.name, contract::CMD_TEST_LED_RING) == 0) {
        led_ring::runTest(cmd.testSeconds);
    } else if (strcmp(cmd.name, contract::CMD_TEST_GPS) == 0) {
        gps_test::start(cmd.testMinutes);
    } else if (strcmp(cmd.name, contract::CMD_DIAG) == 0) {
        diag::start(cmd.diagComponent, cmd.diagSeconds);
    } else if (strcmp(cmd.name, contract::CMD_PLAY_PHRASE) == 0) {
        // The same command again (QoS 1 may deliver twice): only the ack, the phrase is not spoken again
        if (cmd.id[0] == '\0' || strcmp(cmd.id, lastPhraseId) != 0) {
            snprintf(lastPhraseId, sizeof(lastPhraseId), "%s", cmd.id);
            if (!voice::play(cmd.phrase)) {
                ack(cmd.id, false, contract::ERROR_NOT_FOUND);  // voice logged it and beeped
                return;
            }
        }
    } else if (strcmp(cmd.name, contract::CMD_CALIBRATE_COMPASS) == 0) {
        // The ack comes at once (started); the result follows as a log line and in the part `compass`
        if (!compass::startCalibration(cmd.calibrateSeconds)) {
            LOG_WARN("Commando calibrate_compass geweigerd: het kompas werkt niet");
            ack(cmd.id, false, contract::ERROR_SENSOR_UNAVAILABLE);
            return;
        }
    } else if (strcmp(cmd.name, contract::CMD_ALIGN_RING) == 0) {
        if (strcmp(cmd.alignStep, contract::ALIGN_RING_STEP_START) == 0) {
            if (!compass::startAlignment()) {
                LOG_WARN("Commando align_ring geweigerd: het kompas werkt niet");
                ack(cmd.id, false, contract::ERROR_SENSOR_UNAVAILABLE);
                return;
            }
        } else if (strcmp(cmd.alignStep, contract::ALIGN_RING_STEP_CONFIRM) == 0) {
            compass::ConfirmResult confirmed = compass::confirmAlignment();
            if (confirmed != compass::ConfirmResult::Ok) {
                bool notStarted = confirmed == compass::ConfirmResult::NotStarted;
                if (notStarted) LOG_WARN("Commando align_ring confirm geweigerd: uitlijnen is niet gestart");
                ack(cmd.id, false, notStarted ? contract::ERROR_INVALID_ARGS : contract::ERROR_SENSOR_UNAVAILABLE);
                return;
            }
        } else if (!compass::cancelAlignment()) {
            LOG_WARN("Commando align_ring cancel geweigerd: uitlijnen is niet gestart");
            ack(cmd.id, false, contract::ERROR_INVALID_ARGS);
            return;
        }
    } else if (strcmp(cmd.name, contract::CMD_TEST_SPEAKER) == 0) {
        if (!audio::playTestTone(cmd.testSeconds)) {
            LOG_WARN("Commando test_speaker geweigerd: de speaker is niet gestart");
            ack(cmd.id, false, contract::ERROR_SENSOR_UNAVAILABLE);
            return;
        }
    }
    ack(cmd.id, true, nullptr);
}

}  // namespace commands
