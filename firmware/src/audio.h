#pragma once

#include <stddef.h>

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
size_t measurements(contract::Measurement* out, size_t max);
/** Diagnosis of the microphone for the diag message; the texts stay valid until the next call. */
size_t micDiag(contract::DiagField* out, size_t max);

}  // namespace audio
