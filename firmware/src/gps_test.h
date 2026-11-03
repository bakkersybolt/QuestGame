#pragma once

// Satellite test for outside (command test_gps): runs without wifi, shows the GPS on the led ring
// (lib/gps_test: led 1 red, one green led per used satellite) and stops after its time or with the thumb button.
// The result (most satellites, time to the first) goes into the detail of the gps part, so the app shows it
// once the controller is back home.
namespace gps_test {

/** Starts (or restarts) for `minutes` (1-60, also limited here); 0 stops. */
void start(int minutes);
void stop(const char* why);
bool active();
void maintain();

}  // namespace gps_test
