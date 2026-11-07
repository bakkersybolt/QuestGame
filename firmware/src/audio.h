#pragma once

#include <stddef.h>
#include <stdint.h>

#include "messages.h"

// Microphone (PDM on I2S0, the only port with PDM RX on the S3) and speaker (MAX98357 on I2S1, 16 bit).
// The microphone gives a sound level per second (mic_db, dBFS); a signal that never changes means no
// microphone. At start (and every 30 s while silent) it tries both wire orders and both channels, and reports
// what it saw. The speaker cannot check itself: test it with `test_speaker`.
// Without new samples the I2S driver sends zeros: silence (the amplifier has no shutdown pin connected).
namespace audio {

void begin();
void maintain();
/** Plays a soft tone for `seconds` (1-3, also limited here); false when the speaker did not start. */
bool playTestTone(int seconds);
/** True when the speaker (I2S1) started. */
bool speakerReady();
/** A short beep (150 ms), e.g. for a missing phrase; false when the speaker did not start. */
bool beep();
/** True while a test tone or beep plays (the voice waits). */
bool toneActive();
/** True while something plays or played less than a second ago (the microphone probe waits meanwhile). */
bool speakerActive();
/**
 * Writes up to `count` stereo frames (16 kHz, 16 bit, L and R) to the speaker without waiting; returns how many
 * frames fitted in the DMA buffers (~256 ms). Used by the voice to play a WAV in pieces.
 */
size_t writeSpeaker(const int16_t* frames, size_t count);
size_t measurements(contract::Measurement* out, size_t max);
/** Diagnosis of the microphone for the diag message; the texts stay valid until the next call. */
size_t micDiag(contract::DiagField* out, size_t max);

}  // namespace audio
