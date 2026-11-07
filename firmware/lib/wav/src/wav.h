#pragma once

#include <stddef.h>
#include <stdint.h>

// Reading the WAV files of the voice (firmware/data/phrases/<key>.wav, made by tools/make_phrases.py).
// No Arduino code: tested natively (`pio test -e native`, firmware/test/test_wav/).
namespace wav {

// The only format the speaker plays: what tools/make_phrases.py writes
constexpr uint32_t SAMPLE_RATE = 16000;
constexpr uint16_t CHANNELS = 1;
constexpr uint16_t BITS_PER_SAMPLE = 16;
// Read this many bytes from the start of a file for parseHeader(); the header of make_phrases.py is 44 bytes,
// other tools may put extra chunks (LIST, fact) before the data
constexpr size_t HEADER_READ = 256;

struct Format {
    uint16_t channels = 0;
    uint32_t sampleRate = 0;
    uint16_t bitsPerSample = 0;
    uint32_t dataOffset = 0;  // first byte of the samples in the file
    uint32_t dataSize = 0;    // bytes of samples, limited to what the file really holds
};

enum class Result {
    Ok,
    NotRiff,      // no "RIFF....WAVE" at the start
    NoFormat,     // no fmt chunk before the data (or it is too short)
    NotPcm,       // compressed or float
    Unsupported,  // PCM, but not mono 16 kHz 16 bit
    NoData,       // no data chunk within the bytes read
};

/**
 * Reads the header in `buf` (the first `len` bytes of a file of `fileSize` bytes) into `out`. Walks the chunks
 * (with their padding byte) up to the data chunk and checks the format against the constants above.
 */
Result parseHeader(const uint8_t* buf, size_t len, uint32_t fileSize, Format& out);

/** Short Dutch description for a log line ("geen WAV-bestand", ...). */
const char* describe(Result result);

/** Length of the samples in milliseconds. */
uint32_t durationMs(const Format& format);

/**
 * Turns `frames` mono samples into stereo frames for I2S (left = right; the MAX98357 plays (L+R)/2) at
 * `volumePct` (0-100, higher is clamped). `out` holds 2 * `frames` samples.
 */
void monoToStereo(const int16_t* in, size_t frames, int16_t* out, uint8_t volumePct);

}  // namespace wav
