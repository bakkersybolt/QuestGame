#include "components.h"

#include <Arduino.h>
#include <string.h>

#include "messages.h"
#include "mqtt_link.h"
#include "remote_log.h"

namespace components {

namespace {

constexpr size_t COUNT = static_cast<size_t>(Id::Count);
constexpr unsigned long MIN_GAP_MS = 1000;

const char* const IDS[COUNT] = {
    contract::COMPONENT_IMU,        contract::COMPONENT_COMPASS, contract::COMPONENT_CLIMATE,
    contract::COMPONENT_GPS,        contract::COMPONENT_BATTERY, contract::COMPONENT_CAMERA,
    contract::COMPONENT_STORAGE,    contract::COMPONENT_MICROPHONE, contract::COMPONENT_SPEAKER,
    contract::COMPONENT_LED_RING,   contract::COMPONENT_KEYPAD,  contract::COMPONENT_BUTTON,
};

const char* stateName(State state) {
    switch (state) {
        case State::Ok:
            return contract::COMP_STATE_OK;
        case State::Missing:
            return contract::COMP_STATE_MISSING;
        case State::Error:
            return contract::COMP_STATE_ERROR;
        case State::Unchecked:
            return contract::COMP_STATE_UNCHECKED;
        case State::Disabled:
            return contract::COMP_STATE_DISABLED;
    }
    return contract::COMP_STATE_ERROR;
}

struct Entry {
    State state = State::Missing;
    char detail[64] = "nog niet gecontroleerd";
};

Entry entries[COUNT];
bool logFull = false;
// contract::ERROR_STORAGE_FULL first, so the app can recognise it
constexpr const char* LOG_FULL_DETAIL = "storage_full: log op flash vol, loggen gestopt";
bool dirty = true;
bool wasConnected = false;
unsigned long lastPublished = 0;

bool publish() {
    contract::ComponentStatus items[COUNT];
    for (size_t i = 0; i < COUNT; i++) {
        items[i] = {IDS[i], stateName(entries[i].state), entries[i].detail};
    }
    if (logFull) {
        size_t storage = static_cast<size_t>(Id::Storage);
        items[storage] = {IDS[storage], contract::COMP_STATE_ERROR, LOG_FULL_DETAIL};
    }
    static char payload[1536];  // ~700 bytes normally, ~1.3 KB with 12 long explanations
    if (!contract::buildComponents(payload, sizeof(payload), items, COUNT)) {
        LOG_ERROR("components-bericht past niet in de buffer");
        return true;  // retrying does not help
    }
    return mqtt_link::publish(contract::KIND_COMPONENTS, payload, 1, true);
}

}  // namespace

void set(Id id, State state, const char* detail) {
    size_t i = static_cast<size_t>(id);
    if (i >= COUNT) {
        return;
    }
    Entry& e = entries[i];
    const char* text = detail ? detail : "";
    if (e.state == state && strncmp(e.detail, text, sizeof(e.detail) - 1) == 0) {
        return;
    }
    if (e.state != state) {
        LOG_INFO("Onderdeel %s: %s%s%s", IDS[i], stateName(state), text[0] ? " - " : "", text);
    }
    e.state = state;
    strncpy(e.detail, text, sizeof(e.detail) - 1);
    e.detail[sizeof(e.detail) - 1] = '\0';
    dirty = true;
}

void setLogFull(bool full) {
    if (full == logFull) {
        return;
    }
    logFull = full;
    dirty = true;
}

void republish() {
    dirty = true;
}

State state(Id id) {
    size_t i = static_cast<size_t>(id);
    return i < COUNT ? entries[i].state : State::Missing;
}

void maintain() {
    bool connected = mqtt_link::connected();
    if (connected && !wasConnected) {
        dirty = true;  // retained, but publish again: the backend may have missed it, and it starts fresh
    }
    wasConnected = connected;
    if (!connected || !dirty || millis() - lastPublished < MIN_GAP_MS) {
        return;
    }
    if (publish()) {
        dirty = false;
        lastPublished = millis();
    }
}

}  // namespace components
