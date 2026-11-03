// Native tests of the satellite test on the led ring: `pio test -e native`.
#include <string.h>
#include <unity.h>

#include "gps_ring.h"

using namespace gps_ring;

void setUp() {}
void tearDown() {}

static int count(const Color* leds, Color c) {
    int n = 0;
    for (int i = 0; i < LEDS; i++) n += leds[i] == c;
    return n;
}

static void test_red_then_one_green_per_satellite() {
    Color leds[LEDS];
    pattern(0, true, true, leds);
    TEST_ASSERT_TRUE(leds[0] == Color::Red);
    TEST_ASSERT_EQUAL(0, count(leds, Color::Green));
    pattern(3, true, false, leds);
    TEST_ASSERT_TRUE(leds[0] == Color::Red);  // no blinking while the GPS works
    TEST_ASSERT_EQUAL(3, count(leds, Color::Green));
    TEST_ASSERT_TRUE(leds[1] == Color::Green && leds[3] == Color::Green && leds[4] == Color::Off);
    pattern(12, true, true, leds);
    TEST_ASSERT_EQUAL(7, count(leds, Color::Green));
    TEST_ASSERT_TRUE(leds[0] == Color::Red);
}

static void test_blinks_red_without_gps() {
    Color leds[LEDS];
    pattern(5, false, true, leds);
    TEST_ASSERT_TRUE(leds[0] == Color::Red);
    TEST_ASSERT_EQUAL(0, count(leds, Color::Green));
    pattern(5, false, false, leds);
    TEST_ASSERT_EQUAL(LEDS, count(leds, Color::Off));
}

static void test_result_text() {
    char buf[64];
    formatResult(buf, sizeof(buf), 6, 135, 15);
    TEST_ASSERT_EQUAL_STRING("test: max 6 satellieten, eerste na 2:15", buf);
    formatResult(buf, sizeof(buf), 0, -1, 15);
    TEST_ASSERT_EQUAL_STRING("test: geen satellieten in 15 min", buf);
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_red_then_one_green_per_satellite);
    RUN_TEST(test_blinks_red_without_gps);
    RUN_TEST(test_result_text);
    return UNITY_END();
}
