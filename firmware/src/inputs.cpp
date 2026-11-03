#include "inputs.h"

#include <Arduino.h>

#include "components.h"
#include "keypad_ladder.h"
#include "pins.h"
#include "remote_log.h"

namespace inputs {

namespace {

using components::Id;
using components::State;

constexpr unsigned long SAMPLE_MS = 5;

keypad_ladder::Debouncer keypad(30);
keypad_ladder::Debouncer button(30);  // same logic: 0 = released, 1 = pressed
int keypadMv = 0;
bool buttonSeen = false, keypadSeen = false;
unsigned long lastSample = 0;

}  // namespace

void begin() {
    pinMode(pins::BUTTON, INPUT_PULLUP);
    analogSetPinAttenuation(pins::KEYPAD_ADC, ADC_11db);
    components::set(Id::Button, State::Unchecked, "druk een keer op de knop");
    components::set(Id::Keypad, State::Unchecked, "druk een keer op een toets");
}

bool maintain() {
    unsigned long now = millis();
    if (now - lastSample < SAMPLE_MS) {
        return false;
    }
    lastSample = now;
    bool changed = false;

    if (button.update(digitalRead(pins::BUTTON) == LOW ? 1 : 0, now)) {
        changed = true;
        LOG_DEBUG("Duimknop %s", button.key() ? "ingedrukt" : "losgelaten");
        if (button.key() && !buttonSeen) {
            buttonSeen = true;
            components::set(Id::Button, State::Ok, nullptr);
        }
    }

    keypadMv = analogReadMilliVolts(pins::KEYPAD_ADC);
    if (keypad.update(keypad_ladder::decode(keypadMv), now)) {
        changed = true;
        LOG_DEBUG("Keypad: toets %d (%d mV)", keypad.key(), keypadMv);
        if (keypad.key() && !keypadSeen) {
            keypadSeen = true;
            components::set(Id::Keypad, State::Ok, nullptr);
        }
    }
    return changed;
}

bool buttonPressed() {
    return button.key() != 0;
}

int keypadKey() {
    return keypad.key();
}

size_t measurements(contract::Measurement* out, size_t max) {
    size_t n = 0;
    if (n < max) out[n++] = {contract::MEASURE_KEYPAD_KEY, static_cast<double>(keypad.key())};
    if (n < max) out[n++] = {contract::MEASURE_KEYPAD_MV, static_cast<double>(keypadMv)};
    return n;
}

}  // namespace inputs
