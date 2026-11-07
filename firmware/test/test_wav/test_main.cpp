// Native tests of the WAV header check of the voice: `pio test -e native`.
#include <string.h>
#include <unity.h>

#include "wav.h"

void setUp() {}
void tearDown() {}

namespace {

void put16(uint8_t* p, uint16_t v) {
    p[0] = static_cast<uint8_t>(v);
    p[1] = static_cast<uint8_t>(v >> 8);
}

void put32(uint8_t* p, uint32_t v) {
    for (int i = 0; i < 4; i++) p[i] = static_cast<uint8_t>(v >> (8 * i));
}

// Writes a header like Python's wave module (44 bytes), optionally with an extra chunk before the data.
// Returns the offset of the samples.
size_t header(uint8_t* buf, uint16_t channels, uint32_t rate, uint16_t bits, uint32_t dataSize,
              uint32_t extraChunk = 0, uint16_t tag = 1) {
    memcpy(buf, "RIFF", 4);
    put32(buf + 4, 36 + dataSize);
    memcpy(buf + 8, "WAVE", 4);
    memcpy(buf + 12, "fmt ", 4);
    put32(buf + 16, 16);
    put16(buf + 20, tag);
    put16(buf + 22, channels);
    put32(buf + 24, rate);
    put32(buf + 28, rate * channels * bits / 8);
    put16(buf + 32, static_cast<uint16_t>(channels * bits / 8));
    put16(buf + 34, bits);
    size_t pos = 36;
    if (extraChunk) {
        memcpy(buf + pos, "LIST", 4);
        put32(buf + pos + 4, extraChunk);
        memset(buf + pos + 8, 'x', extraChunk + (extraChunk & 1));
        pos += 8 + extraChunk + (extraChunk & 1);
    }
    memcpy(buf + pos, "data", 4);
    put32(buf + pos + 4, dataSize);
    return pos + 8;
}

}  // namespace

static void test_header_of_make_phrases_is_ok() {
    uint8_t buf[64];
    size_t offset = header(buf, 1, 16000, 16, 32000);
    TEST_ASSERT_EQUAL(44, offset);
    wav::Format f;
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::Ok), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 44 + 32000, f)));
    TEST_ASSERT_EQUAL(44, f.dataOffset);
    TEST_ASSERT_EQUAL(32000, f.dataSize);
    TEST_ASSERT_EQUAL(1000, wav::durationMs(f));
}

static void test_extra_chunk_with_odd_size_is_skipped() {
    uint8_t buf[128];
    size_t offset = header(buf, 1, 16000, 16, 100, 5);
    TEST_ASSERT_EQUAL(36 + 8 + 6 + 8, offset);
    wav::Format f;
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::Ok), static_cast<int>(wav::parseHeader(buf, sizeof(buf), offset + 100, f)));
    TEST_ASSERT_EQUAL(offset, f.dataOffset);
}

static void test_data_size_is_limited_to_the_file() {
    uint8_t buf[64];
    header(buf, 1, 16000, 16, 0xFFFFFFFF);  // streaming tools write "unknown" here
    wav::Format f;
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::Ok), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 44 + 1001, f)));
    TEST_ASSERT_EQUAL(1000, f.dataSize);  // whole samples only
}

static void test_wrong_formats_are_refused() {
    uint8_t buf[64];
    wav::Format f;
    header(buf, 2, 16000, 16, 10);
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::Unsupported), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 54, f)));
    header(buf, 1, 22050, 16, 10);
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::Unsupported), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 54, f)));
    header(buf, 1, 16000, 8, 10);
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::Unsupported), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 54, f)));
    header(buf, 1, 16000, 16, 10, 0, 3);  // IEEE float
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::NotPcm), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 54, f)));
}

static void test_broken_files_are_refused() {
    uint8_t buf[64];
    wav::Format f;
    memset(buf, 0, sizeof(buf));
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::NotRiff), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 64, f)));
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::NotRiff), static_cast<int>(wav::parseHeader(buf, 4, 4, f)));
    header(buf, 1, 16000, 16, 10);
    // Cut off before the data chunk
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::NoData), static_cast<int>(wav::parseHeader(buf, 38, 38, f)));
    // Cut off inside the fmt chunk
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::NoFormat), static_cast<int>(wav::parseHeader(buf, 24, 24, f)));
    // Data before fmt
    memcpy(buf + 12, "data", 4);
    TEST_ASSERT_EQUAL(static_cast<int>(wav::Result::NoFormat), static_cast<int>(wav::parseHeader(buf, sizeof(buf), 64, f)));
    TEST_ASSERT_EQUAL_STRING("geen WAV-bestand", wav::describe(wav::Result::NotRiff));
}

static void test_mono_to_stereo_with_volume() {
    const int16_t in[3] = {1000, -32768, 32767};
    int16_t out[6];
    wav::monoToStereo(in, 3, out, 50);
    const int16_t expected[6] = {500, 500, -16384, -16384, 16383, 16383};
    TEST_ASSERT_EQUAL_INT16_ARRAY(expected, out, 6);
    wav::monoToStereo(in, 3, out, 200);  // clamped to 100 %
    TEST_ASSERT_EQUAL_INT16(32767, out[4]);
    TEST_ASSERT_EQUAL_INT16(-32768, out[2]);
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_header_of_make_phrases_is_ok);
    RUN_TEST(test_extra_chunk_with_odd_size_is_skipped);
    RUN_TEST(test_data_size_is_limited_to_the_file);
    RUN_TEST(test_wrong_formats_are_refused);
    RUN_TEST(test_broken_files_are_refused);
    RUN_TEST(test_mono_to_stereo_with_volume);
    return UNITY_END();
}
