// Native tests of the head (pattern per mode, phrase per change): `pio test -e native`.
// Only the pure, inline part of src/head.h is used here (test_build_src = no: src/ is not compiled).
#include <unity.h>

#include "contract.h"
#include "../../src/head.h"

using head::Mode;
using head::Rgb;

void setUp() {}
void tearDown() {}

static void test_parse_and_name_round_trip() {
    TEST_ASSERT_TRUE(head::parse("low_energy") == Mode::LowEnergy);
    TEST_ASSERT_TRUE(head::parse("connected") == Mode::Connected);
    TEST_ASSERT_TRUE(head::parse("unlinked") == Mode::Unlinked);
    // Nothing stored, or an unknown value: unlinked
    TEST_ASSERT_TRUE(head::parse(nullptr) == Mode::Unlinked);
    TEST_ASSERT_TRUE(head::parse("") == Mode::Unlinked);
    TEST_ASSERT_TRUE(head::parse("sleeping") == Mode::Unlinked);
    TEST_ASSERT_EQUAL_STRING("low_energy", head::name(Mode::LowEnergy));
    TEST_ASSERT_EQUAL_STRING("connected", head::name(Mode::Connected));
    TEST_ASSERT_EQUAL_STRING("unlinked", head::name(Mode::Unlinked));
}

static void test_unlinked_blinks_red_every_1100_ms() {
    Rgb leds[head::LEDS];
    head::pattern(Mode::Unlinked, 0, leds);
    for (const Rgb& led : leds) TEST_ASSERT_TRUE(led == head::RED);
    head::pattern(Mode::Unlinked, 549, leds);
    TEST_ASSERT_TRUE(leds[7] == head::RED);
    head::pattern(Mode::Unlinked, 550, leds);
    for (const Rgb& led : leds) TEST_ASSERT_TRUE(led == head::OFF);
    head::pattern(Mode::Unlinked, 1100, leds);
    TEST_ASSERT_TRUE(leds[0] == head::RED);
    head::pattern(Mode::Unlinked, 1100UL * 1000 + 600, leds);  // still in step after a long time
    TEST_ASSERT_TRUE(leds[0] == head::OFF);
}

static void test_low_energy_is_calm_grey_with_gold() {
    Rgb first[head::LEDS], later[head::LEDS];
    head::pattern(Mode::LowEnergy, 0, first);
    head::pattern(Mode::LowEnergy, 777, later);
    int grey = 0, gold = 0;
    for (int i = 0; i < head::LEDS; i++) {
        TEST_ASSERT_TRUE(first[i] == later[i]);  // calm: does not change over time
        grey += first[i] == head::GREY;
        gold += first[i] == head::GOLD;
    }
    TEST_ASSERT_EQUAL(4, grey);
    TEST_ASSERT_EQUAL(4, gold);
}

static void test_connected_is_soft_white() {
    Rgb leds[head::LEDS];
    head::pattern(Mode::Connected, 123, leds);
    for (const Rgb& led : leds) TEST_ASSERT_TRUE(led == head::SOFT_WHITE);
}

static void test_brightness_stays_below_full() {
    // led_ring caps the brightness at 20 %; the head itself never asks more than full red
    const Rgb colours[] = {head::GREY, head::GOLD, head::SOFT_WHITE};
    for (const Rgb& c : colours) {
        TEST_ASSERT_TRUE(c.r <= 128 && c.g <= 128 && c.b <= 128);
    }
}

static void test_boot_phrase_only_when_unlinked() {
    TEST_ASSERT_EQUAL_STRING(contract::PHRASE_NOT_CONNECTED_LOG_IN, head::bootPhrase(Mode::Unlinked));
    TEST_ASSERT_NULL(head::bootPhrase(Mode::LowEnergy));
    TEST_ASSERT_NULL(head::bootPhrase(Mode::Connected));
}

static void test_change_phrase_only_on_a_real_change() {
    TEST_ASSERT_EQUAL_STRING(contract::PHRASE_CONNECTED_LOW_ENERGY, head::changePhrase(Mode::Unlinked, Mode::LowEnergy));
    TEST_ASSERT_EQUAL_STRING(contract::PHRASE_NOT_CONNECTED_LOG_IN, head::changePhrase(Mode::LowEnergy, Mode::Unlinked));
    TEST_ASSERT_EQUAL_STRING(contract::PHRASE_NOT_CONNECTED_LOG_IN, head::changePhrase(Mode::Connected, Mode::Unlinked));
    TEST_ASSERT_EQUAL_STRING(contract::PHRASE_CONNECTED_LOW_ENERGY, head::changePhrase(Mode::Connected, Mode::LowEnergy));
    // The same value again (retained after a reconnect): no voice
    TEST_ASSERT_NULL(head::changePhrase(Mode::LowEnergy, Mode::LowEnergy));
    TEST_ASSERT_NULL(head::changePhrase(Mode::Unlinked, Mode::Unlinked));
    // Connected has no phrase yet
    TEST_ASSERT_NULL(head::changePhrase(Mode::LowEnergy, Mode::Connected));
}

static void test_signal_colours_of_the_guardians() {
    Rgb color = head::OFF;
    TEST_ASSERT_TRUE(head::signalColor("wind", color));
    TEST_ASSERT_TRUE(color == head::WIND);
    TEST_ASSERT_TRUE(head::signalColor("fire", color));
    TEST_ASSERT_TRUE(color == head::FIRE);
    TEST_ASSERT_TRUE(head::signalColor("ice", color));
    TEST_ASSERT_TRUE(head::signalColor("water", color));
    TEST_ASSERT_TRUE(color == head::WATER);
    TEST_ASSERT_FALSE(head::signalColor("purple", color));
    TEST_ASSERT_FALSE(head::signalColor(nullptr, color));
    TEST_ASSERT_TRUE(color == head::WATER);  // unchanged on an unknown colour
}

static void test_contact_flashes_four_times() {
    Rgb leds[head::LEDS];
    int flashes = 0;
    bool wasOn = false;
    for (unsigned long ms = 0; ms < 2000; ms += 10) {
        bool running = head::signalPattern(head::WIND, ms, leds);
        if (!running) {
            TEST_ASSERT_EQUAL(1600, ms);  // 4 x (200 on + 200 off)
            break;
        }
        bool on = leds[0] == head::WIND;
        for (const Rgb& led : leds) TEST_ASSERT_TRUE(led == leds[0]);
        if (on && !wasOn) flashes++;
        wasOn = on;
    }
    TEST_ASSERT_EQUAL(4, flashes);
    TEST_ASSERT_TRUE(head::signalPattern(head::WIND, 199, leds));
    TEST_ASSERT_TRUE(leds[3] == head::WIND);
    TEST_ASSERT_TRUE(head::signalPattern(head::WIND, 200, leds));
    TEST_ASSERT_TRUE(leds[3] == head::OFF);
}

static void test_storage_full_flash() {
    TEST_ASSERT_TRUE(head::storageFullFlash(0));
    TEST_ASSERT_TRUE(head::storageFullFlash(299));
    TEST_ASSERT_FALSE(head::storageFullFlash(300));
    TEST_ASSERT_FALSE(head::storageFullFlash(3999));
    TEST_ASSERT_TRUE(head::storageFullFlash(4000));
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_signal_colours_of_the_guardians);
    RUN_TEST(test_contact_flashes_four_times);
    RUN_TEST(test_storage_full_flash);
    RUN_TEST(test_parse_and_name_round_trip);
    RUN_TEST(test_unlinked_blinks_red_every_1100_ms);
    RUN_TEST(test_low_energy_is_calm_grey_with_gold);
    RUN_TEST(test_connected_is_soft_white);
    RUN_TEST(test_brightness_stays_below_full);
    RUN_TEST(test_boot_phrase_only_when_unlinked);
    RUN_TEST(test_change_phrase_only_on_a_real_change);
    return UNITY_END();
}
