#pragma once

// The state of every part of the controller (sensors, led ring, speaker, ...), published on the retained topic
// `components` after every (re)connect and shortly after a change. The modules (sensors, inputs, audio,
// led_ring, storage) set their own state; the app shows it on the device screen.
namespace components {

// Same order as component_ids in contract/messages.json
enum class Id { Imu, Compass, Climate, Gps, Battery, Camera, Storage, Microphone, Speaker, LedRing, Keypad, Button, Count };

enum class State { Ok, Missing, Error, Unchecked, Disabled };

/** Sets the state with an optional explanation (copied, max 63 chars); a real change is published soon. */
void set(Id id, State state, const char* detail = nullptr);
State state(Id id);
/**
 * The log store on LittleFS is full (log_store): the part `storage` is then published as error with the detail
 * "storage_full: …" whatever the microSD reports, until it has room again.
 */
void setLogFull(bool full);
/** Publishes again soon even when nothing changed (e.g. the outcome of a calibration with the same detail). */
void republish();
/** Publishes after a (re)connect to the broker and after changes, at most once per second. */
void maintain();

}  // namespace components
