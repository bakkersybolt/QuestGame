#include "status_led.h"

#include <Arduino.h>

#ifndef LED_PIN
#define LED_PIN 2
#endif

namespace status_led {

namespace {
Mode mode = Mode::Connecting;
int blinksLeft = 0;  // half periods (on + off) of a blink command
unsigned long lastToggle = 0;
bool ledOn = false;

void set(bool on) {
    ledOn = on;
    digitalWrite(LED_PIN, on ? HIGH : LOW);
    lastToggle = millis();
}
}  // namespace

void begin() {
    pinMode(LED_PIN, OUTPUT);
    set(false);
}

void setMode(Mode newMode) {
    mode = newMode;
}

void blink(int times) {
    blinksLeft = times * 2;
    set(false);
}

void update() {
    unsigned long elapsed = millis() - lastToggle;
    if (blinksLeft > 0) {
        if (elapsed >= 200) {
            set(!ledOn);
            blinksLeft--;
        }
        return;
    }
    switch (mode) {
        case Mode::WaitingForSetup:
            if (elapsed >= 100) set(!ledOn);
            break;
        case Mode::Connecting:
            if (elapsed >= 500) set(!ledOn);
            break;
        case Mode::Connected:
            if (ledOn && elapsed >= 50) set(false);
            else if (!ledOn && elapsed >= 3000) set(true);
            break;
    }
}

}  // namespace status_led
