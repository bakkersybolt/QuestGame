#include "wav.h"

#include <string.h>

namespace wav {

namespace {

constexpr uint16_t FORMAT_PCM = 1;
constexpr uint16_t FORMAT_EXTENSIBLE = 0xFFFE;  // PCM with an extra subformat; plain PCM is enough here

uint16_t u16(const uint8_t* p) {
    return static_cast<uint16_t>(p[0] | (p[1] << 8));
}

uint32_t u32(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) | (static_cast<uint32_t>(p[1]) << 8) | (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}

}  // namespace

Result parseHeader(const uint8_t* buf, size_t len, uint32_t fileSize, Format& out) {
    out = Format();
    if (len < 12 || memcmp(buf, "RIFF", 4) != 0 || memcmp(buf + 8, "WAVE", 4) != 0) {
        return Result::NotRiff;
    }
    bool haveFormat = false;
    size_t pos = 12;
    while (pos + 8 <= len) {
        const uint8_t* chunk = buf + pos;
        uint32_t size = u32(chunk + 4);
        size_t body = pos + 8;
        if (memcmp(chunk, "fmt ", 4) == 0) {
            if (size < 16 || body + 16 > len) {
                return Result::NoFormat;
            }
            uint16_t tag = u16(buf + body);
            if (tag != FORMAT_PCM && tag != FORMAT_EXTENSIBLE) {
                return Result::NotPcm;
            }
            out.channels = u16(buf + body + 2);
            out.sampleRate = u32(buf + body + 4);
            out.bitsPerSample = u16(buf + body + 14);
            haveFormat = true;
        } else if (memcmp(chunk, "data", 4) == 0) {
            if (!haveFormat) {
                return Result::NoFormat;
            }
            if (out.channels != CHANNELS || out.sampleRate != SAMPLE_RATE || out.bitsPerSample != BITS_PER_SAMPLE) {
                return Result::Unsupported;
            }
            out.dataOffset = static_cast<uint32_t>(body);
            uint32_t available = fileSize > out.dataOffset ? fileSize - out.dataOffset : 0;
            out.dataSize = size < available ? size : available;
            out.dataSize -= out.dataSize % 2;  // whole samples only
            return Result::Ok;
        }
        // Next chunk; a chunk with an odd size has one padding byte
        uint64_t next = static_cast<uint64_t>(body) + size + (size & 1u);
        if (next > len) {
            break;
        }
        pos = static_cast<size_t>(next);
    }
    return haveFormat ? Result::NoData : Result::NoFormat;
}

const char* describe(Result result) {
    switch (result) {
        case Result::Ok:
            return "ok";
        case Result::NotRiff:
            return "geen WAV-bestand";
        case Result::NoFormat:
            return "geen formaat (fmt) gevonden";
        case Result::NotPcm:
            return "geen PCM (gecomprimeerd of float)";
        case Result::Unsupported:
            return "niet mono 16 kHz 16 bit";
        case Result::NoData:
            return "geen geluid (data) gevonden";
    }
    return "onbekend";
}

uint32_t durationMs(const Format& format) {
    uint32_t bytesPerSecond = format.sampleRate * format.channels * (format.bitsPerSample / 8u);
    if (bytesPerSecond == 0) {
        return 0;
    }
    return static_cast<uint32_t>(static_cast<uint64_t>(format.dataSize) * 1000u / bytesPerSecond);
}

void monoToStereo(const int16_t* in, size_t frames, int16_t* out, uint8_t volumePct) {
    int32_t volume = volumePct > 100 ? 100 : volumePct;
    for (size_t i = 0; i < frames; i++) {
        int16_t v = static_cast<int16_t>(static_cast<int32_t>(in[i]) * volume / 100);
        out[2 * i] = v;
        out[2 * i + 1] = v;
    }
}

}  // namespace wav
