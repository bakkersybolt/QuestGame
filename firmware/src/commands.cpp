#include "commands.h"

#include <Arduino.h>
#include <stdio.h>
#include <string.h>

#include "audio.h"
#include "compass.h"
#include "diag.h"
#include "gps_test.h"
#include "head.h"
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

// QoS 1 may deliver a command twice: the last REMEMBERED ids get their earlier answer again, without running
constexpr size_t REMEMBERED = 8;
// align_ring start without confirm or cancel: compass.cpp cancels it after this long (ALIGN_TIMEOUT_MS)
constexpr unsigned long ALIGN_TIMEOUT_MS = 120000;

struct Answer {
    char id[sizeof(contract::Command::id)];
    bool ok;
    const char* error;  // a contract::ERROR_* constant or nullptr
};

Answer answers[REMEMBERED] = {};
size_t nextAnswer = 0;

// Calibration and alignment come before a signal on the ring: the window in which they run, as started here
unsigned long calibratingUntil = 0;
bool aligning = false;
unsigned long alignStarted = 0;

void ack(const char* id, bool ok, const char* error) {
    char payload[160];
    if (id[0] && contract::buildAck(payload, sizeof(payload), id, ok, error)) {
        mqtt_link::publish(contract::KIND_ACK, payload, 1, false);
    }
}

const Answer* remembered(const char* id) {
    if (id[0] == '\0') return nullptr;
    for (const Answer& answer : answers) {
        if (strcmp(answer.id, id) == 0) return &answer;
    }
    return nullptr;
}

void finish(const char* id, bool ok, const char* error) {
    if (id[0] != '\0') {
        Answer& answer = answers[nextAnswer];
        nextAnswer = (nextAnswer + 1) % REMEMBERED;
        snprintf(answer.id, sizeof(answer.id), "%s", id);
        answer.ok = ok;
        answer.error = error;
    }
    ack(id, ok, error);
}

bool compassOwnsRingFirst() {
    unsigned long now = millis();
    if (aligning && now - alignStarted >= ALIGN_TIMEOUT_MS) aligning = false;
    return aligning || (calibratingUntil != 0 && static_cast<long>(now - calibratingUntil) < 0);
}

/** Runs a valid command; returns the error code for the ack (nullptr = ok). */
const char* run(const contract::Command& cmd) {
    if (strcmp(cmd.name, contract::CMD_BLINK) == 0) {
        status_led::blink(cmd.blinkTimes);
        LOG_INFO("Commando blink: %d keer knipperen", cmd.blinkTimes);
    } else if (strcmp(cmd.name, contract::CMD_PING) == 0) {
        // Nothing to do: the ack is the answer, the backend measures the round trip
    } else if (strcmp(cmd.name, contract::CMD_LIVE) == 0) {
        if (ota_link::updating()) {
            LOG_WARN("Commando live geweigerd: bezig met bijwerken");
            return contract::ERROR_BUSY;
        }
        live_stream::start(cmd.liveSeconds, cmd.liveRateHz);
    } else if (strcmp(cmd.name, contract::CMD_TEST_LED_RING) == 0) {
        led_ring::runTest(cmd.testSeconds);
    } else if (strcmp(cmd.name, contract::CMD_TEST_GPS) == 0) {
        gps_test::start(cmd.testMinutes);
    } else if (strcmp(cmd.name, contract::CMD_DIAG) == 0) {
        diag::start(cmd.diagComponent, cmd.diagSeconds);
    } else if (strcmp(cmd.name, contract::CMD_PLAY_PHRASE) == 0) {
        if (!voice::play(cmd.phrase)) {
            return contract::ERROR_NOT_FOUND;  // voice logged it and beeped
        }
    } else if (strcmp(cmd.name, contract::CMD_CALIBRATE_COMPASS) == 0) {
        // The ack comes at once (started); the result follows as a log line and in the part `compass`
        if (!compass::startCalibration(cmd.calibrateSeconds)) {
            LOG_WARN("Commando calibrate_compass geweigerd: het kompas werkt niet");
            return contract::ERROR_SENSOR_UNAVAILABLE;
        }
        calibratingUntil = millis() + static_cast<unsigned long>(cmd.calibrateSeconds) * 1000UL;
        if (calibratingUntil == 0) calibratingUntil = 1;
    } else if (strcmp(cmd.name, contract::CMD_ALIGN_RING) == 0) {
        if (strcmp(cmd.alignStep, contract::ALIGN_RING_STEP_START) == 0) {
            if (!compass::startAlignment()) {
                LOG_WARN("Commando align_ring geweigerd: het kompas werkt niet");
                return contract::ERROR_SENSOR_UNAVAILABLE;
            }
            aligning = true;
            alignStarted = millis();
        } else if (strcmp(cmd.alignStep, contract::ALIGN_RING_STEP_CONFIRM) == 0) {
            compass::ConfirmResult confirmed = compass::confirmAlignment();
            if (confirmed != compass::ConfirmResult::Ok) {
                bool notStarted = confirmed == compass::ConfirmResult::NotStarted;
                if (notStarted) {
                    aligning = false;
                    LOG_WARN("Commando align_ring confirm geweigerd: uitlijnen is niet gestart");
                }
                return notStarted ? contract::ERROR_INVALID_ARGS : contract::ERROR_SENSOR_UNAVAILABLE;
            }
            aligning = false;
        } else {
            aligning = false;
            if (!compass::cancelAlignment()) {
                LOG_WARN("Commando align_ring cancel geweigerd: uitlijnen is niet gestart");
                return contract::ERROR_INVALID_ARGS;
            }
        }
    } else if (strcmp(cmd.name, contract::CMD_TEST_SPEAKER) == 0) {
        if (!audio::playTestTone(cmd.testSeconds)) {
            LOG_WARN("Commando test_speaker geweigerd: de speaker is niet gestart");
            return contract::ERROR_SENSOR_UNAVAILABLE;
        }
    } else if (strcmp(cmd.name, contract::CMD_SIGNAL) == 0) {
        head::Rgb color;
        if (strcmp(cmd.signalPattern, contract::SIGNAL_PATTERN_CONTACT) != 0 ||
            !head::signalColor(cmd.signalColor, color)) {
            LOG_WARN("Commando signal geweigerd: patroon '%s', kleur '%s'", cmd.signalPattern, cmd.signalColor);
            return contract::ERROR_INVALID_ARGS;
        }
        if (compassOwnsRingFirst()) {
            // Calibration and alignment come first on the ring; the signal is a one-off, it is not shown later
            LOG_INFO("Signaal %s %s niet getoond: het kompas kalibreert of lijnt uit", cmd.signalPattern,
                     cmd.signalColor);
        } else {
            led_ring::startSignal(color);
            LOG_INFO("Signaal %s: de kop flitst 4x %s", cmd.signalPattern, cmd.signalColor);
        }
    }
    return nullptr;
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
    const Answer* earlier = remembered(cmd.id);
    if (earlier) {
        LOG_INFO("Commando %s (%s) al uitgevoerd: alleen de ack", cmd.name, cmd.id);
        ack(cmd.id, earlier->ok, earlier->error);
        return;
    }
    const char* error = run(cmd);
    finish(cmd.id, error == nullptr, error);
}

}  // namespace commands
