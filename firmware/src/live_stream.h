#pragma once

// Live measurements (command `live`): heap, psram_free, rssi and chip_temp_c on devices/<id>/live at `rateHz`,
// QoS 0, not retained; the backend never stores them. A stream always ends by itself: after `seconds` (at most
// LIVE_SECONDS_MAX), with `seconds: 0`, or when the MQTT connection drops. During an OTA update it is paused.
namespace live_stream {

/** Starts (or restarts) a stream; seconds 0 stops. Out-of-range values are clamped to the contract limits. */
void start(int seconds, int rateHz);
void stop();
/** OTA: stop publishing for a while, the end time keeps counting. */
void pause();
void resume();
bool active();
/** Call from loop(): publishes when due and ends the stream when its time is up. */
void maintain();

}  // namespace live_stream
