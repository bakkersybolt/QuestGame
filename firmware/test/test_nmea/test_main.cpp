// Native tests of the NMEA privacy filter: `pio test -e native`. A position must never leave the device.
#include <string.h>
#include <unity.h>

#include "nmea.h"

using namespace nmea;

void setUp() {}
void tearDown() {}

static void expectClean(const char* in, const char* expected) {
    char out[MAX_SENTENCE];
    TEST_ASSERT_TRUE_MESSAGE(sanitize(in, out, sizeof(out)), in);
    TEST_ASSERT_EQUAL_STRING(expected, out);
}

static void expectDropped(const char* in) {
    char out[MAX_SENTENCE];
    TEST_ASSERT_FALSE_MESSAGE(sanitize(in, out, sizeof(out)), in);
}

static void test_position_is_removed_and_checksum_recomputed() {
    expectClean("$GNGGA,123519.000,5221.1234,N,00454.5678,E,1,08,0.9,545.4,M,46.9,M,,*4C", "$GNGGA,123519.000,,,,,1,08,0.9,,,,,,*45");
    expectClean("$GNRMC,123519.000,A,5221.1234,N,00454.5678,E,0.13,309.62,071126,,,A*7B", "$GNRMC,123519.000,A,,,,,,,071126,,,A*45");
    expectClean("$GNGLL,5221.1234,N,00454.5678,E,123519.000,A,A*43", "$GNGLL,,,,,123519.000,A,A*71");
}

static void test_no_digits_of_the_position_remain() {
    const char* inputs[] = {"$GNGGA,123519.000,5221.1234,N,00454.5678,E,1,08,0.9,545.4,M,46.9,M,,*4C", "$GNRMC,123519.000,A,5221.1234,N,00454.5678,E,0.13,309.62,071126,,,A*7B", "$GNGLL,5221.1234,N,00454.5678,E,123519.000,A,A*43"};
    for (const char* in : inputs) {
        char out[MAX_SENTENCE];
        TEST_ASSERT_TRUE(sanitize(in, out, sizeof(out)));
        TEST_ASSERT_NULL_MESSAGE(strstr(out, "5221"), out);
        TEST_ASSERT_NULL_MESSAGE(strstr(out, "00454"), out);
        TEST_ASSERT_NULL_MESSAGE(strstr(out, ",N,"), out);
        TEST_ASSERT_NULL_MESSAGE(strstr(out, "545.4"), out);
    }
}

static void test_sentences_without_position_pass_unchanged() {
    expectClean("$GNGSA,A,3,05,13,15,,,,,,,,,,1.8,0.9,1.5,1*36", "$GNGSA,A,3,05,13,15,,,,,,,,,,1.8,0.9,1.5,1*36");
    expectClean("$GPGSV,2,1,07,05,40,083,30,13,22,301,41,15,67,190,25,18,05,040,*73", "$GPGSV,2,1,07,05,40,083,30,13,22,301,41,15,67,190,25,18,05,040,*73");
    expectClean("$GPTXT,01,01,01,ANTENNA OPEN*25", "$GPTXT,01,01,01,ANTENNA OPEN*25");
    // Without checksum in the input: one is added
    expectClean("$BDGSV,1,1,02,07,45,100,28,10,30,200,", "$BDGSV,1,1,02,07,45,100,28,10,30,200,*67");
}

static void test_other_sentences_and_garbage_are_dropped() {
    expectDropped("$GNVTG,309.62,T,,M,0.13,N,0.2,K,A*1D");                 // speed and course
    expectDropped("$PCAS03,1,1,1,1,1,1*02");  // proprietary
    expectDropped("GNGGA,123519.000,5221.1234,N");  // no $
    expectDropped("$GNGGA");                // no fields
    expectDropped("$GN\x01GA,1,2");        // control character
    expectDropped("");
}

static void test_too_long_is_dropped() {
    char in[200] = "$GPTXT,";
    for (int i = 0; i < 100; i++) strcat(in, "A");
    expectDropped(in);
}

static void test_split_lines() {
    char buf[128] = "$GPGSA,A,1\r\n$GPTXT,x\0\0\n$GPGSV,1";
    size_t len = 10 + 2 + 8 + 3 + 8;
    char* lines[8];
    TEST_ASSERT_EQUAL(3, splitLines(buf, len, lines, 8));
    TEST_ASSERT_EQUAL_STRING("$GPGSA,A,1", lines[0]);
    TEST_ASSERT_EQUAL_STRING("$GPTXT,x", lines[1]);
    TEST_ASSERT_EQUAL_STRING("$GPGSV,1", lines[2]);
    char buf2[64] = "a\nb\nc";
    TEST_ASSERT_EQUAL(2, splitLines(buf2, 5, lines, 2));
}

static void test_summary() {
    Summary summary;
    const char* sentences[] = {"$GNGGA,123519.000,,,,,1,08,0.9,,,,,,*45", "$GNGSA,A,3,05,13,15,,,,,,,,,,1.8,0.9,1.5,1*36", "$GPGSV,2,1,07,05,40,083,30,13,22,301,41,15,67,190,25,18,05,040,*73", "$GPGSV,2,2,07,20,10,120,,24,55,250,33,29,12,330,18*4E", "$BDGSV,1,1,02,07,45,100,28,10,30,200,*67"};
    for (const char* s : sentences) addToSummary(s, summary);
    TEST_ASSERT_EQUAL(9, summary.satsInView);  // 7 GPS + 2 BeiDou
    TEST_ASSERT_EQUAL(41, summary.maxSnr);
    TEST_ASSERT_EQUAL(1, summary.fixQuality);
    TEST_ASSERT_EQUAL(3, summary.fixMode);
    TEST_ASSERT_FLOAT_WITHIN(0.01, 0.9, summary.hdop);
    TEST_ASSERT_EQUAL_STRING("12:35:19", summary.utc);

    Summary empty;
    TEST_ASSERT_EQUAL(-1, empty.satsInView);
    TEST_ASSERT_EQUAL_STRING("", empty.utc);
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_position_is_removed_and_checksum_recomputed);
    RUN_TEST(test_no_digits_of_the_position_remain);
    RUN_TEST(test_sentences_without_position_pass_unchanged);
    RUN_TEST(test_other_sentences_and_garbage_are_dropped);
    RUN_TEST(test_too_long_is_dropped);
    RUN_TEST(test_split_lines);
    RUN_TEST(test_summary);
    return UNITY_END();
}
