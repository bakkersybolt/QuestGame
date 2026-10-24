#pragma once

// The onboard led shows the state without blocking:
//   fast blinking   not set up yet (waiting for provisioning)
//   slow blinking   connecting to wifi / broker
//   short pulse     connected (every 3 seconds)
// A blink command temporarily takes over.
namespace status_led {

enum class Mode { WaitingForSetup, Connecting, Connected };

void begin();
void setMode(Mode mode);
/** Blinks `times` times (command "blink"), then returns to the mode. */
void blink(int times);
void update();

}  // namespace status_led
