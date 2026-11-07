#pragma once

// The voice of the communicator: fixed phrases (`phrases` in the contract) as WAV files on LittleFS
// (/phrases/<key>.wav, mono 16 kHz 16 bit, made by tools/make_phrases.py and uploaded with `pio run -t uploadfs`).
// Plays in pieces through audio::writeSpeaker() (MAX98357) without blocking: maintain() tops up the DMA buffers.
// A new phrase stops the one that plays. A missing or broken file gives a short beep and a log line.
namespace voice {

void begin();  // mounts LittleFS (after audio::begin)
void maintain();
/** Starts phrase `key`; false (beep + log line) when its file is missing or not a valid WAV. */
bool play(const char* key);
bool playing();

}  // namespace voice
