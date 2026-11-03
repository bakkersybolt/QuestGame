#pragma once

#include <stddef.h>

#include "messages.h"

// The thumb button (GPIO 3, active low) and the 1x4 keypad (resistor ladder on ADC GPIO 10), debounced.
// Neither can check itself: they are `unchecked` until the first press, then `ok`.
namespace inputs {

void begin();
/** Reads both every few ms; true when the button or the key changed (then send telemetry right away). */
bool maintain();
bool buttonPressed();
/** 0 = no key, 1-4 = the pressed key. */
int keypadKey();
size_t measurements(contract::Measurement* out, size_t max);

}  // namespace inputs
