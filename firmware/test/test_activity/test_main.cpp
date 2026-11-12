// Native tests of the provisional activity rule (lib/activity): `pio test -e native`.
#include <unity.h>

#include "activity.h"

void setUp() {}
void tearDown() {}

static void test_thresholds() {
    TEST_ASSERT_EQUAL_CHAR('s', activity::classify(0.0f));
    TEST_ASSERT_EQUAL_CHAR('s', activity::classify(0.79f));
    TEST_ASSERT_EQUAL_CHAR('w', activity::classify(0.8f));
    TEST_ASSERT_EQUAL_CHAR('w', activity::classify(2.49f));
    TEST_ASSERT_EQUAL_CHAR('r', activity::classify(2.5f));
    TEST_ASSERT_EQUAL_CHAR('r', activity::classify(4.0f));
}

static void test_pace_over_three_seconds() {
    activity::Window window;
    // Walking at 2 steps per second
    TEST_ASSERT_EQUAL_CHAR('w', window.push(2));
    TEST_ASSERT_EQUAL_CHAR('w', window.push(2));
    TEST_ASSERT_EQUAL_CHAR('w', window.push(2));
    // Running at 3 per second: (2 + 3 + 3) / 3 = 2.67 after two seconds
    TEST_ASSERT_EQUAL_CHAR('w', window.push(3));
    TEST_ASSERT_EQUAL_CHAR('r', window.push(3));
    TEST_ASSERT_EQUAL_CHAR('r', window.push(3));
    // Slowing down and stopping
    TEST_ASSERT_EQUAL_CHAR('r', window.push(2));  // (3 + 3 + 2) / 3 = 2.67
    TEST_ASSERT_EQUAL_CHAR('w', window.push(0));  // (3 + 2 + 0) / 3 = 1.67
    TEST_ASSERT_EQUAL_CHAR('s', window.push(0));  // 2 / 3 = 0.67
    TEST_ASSERT_EQUAL_CHAR('s', window.push(0));
}

static void test_burst_of_the_step_counter_is_spread() {
    // The pedometer reports a few steps at once: 7 in one second, then nothing, counts as a short walk
    activity::Window window;
    TEST_ASSERT_EQUAL_CHAR('s', window.push(0));
    TEST_ASSERT_EQUAL_CHAR('r', window.push(7));  // (0 + 7) / 2 known seconds = 3.5
    TEST_ASSERT_EQUAL_CHAR('w', window.push(0));  // 7 / 3 = 2.33
    TEST_ASSERT_EQUAL_CHAR('w', window.push(0));  // still 7 / 3
    TEST_ASSERT_EQUAL_CHAR('s', window.push(0));
}

static void test_unknown_second() {
    activity::Window window;
    TEST_ASSERT_EQUAL_CHAR('-', window.push(activity::UNKNOWN_STEPS));
    // Only the known seconds count: 3 steps in 1 known second is a run
    TEST_ASSERT_EQUAL_CHAR('r', window.push(3));
    window.reset();
    TEST_ASSERT_EQUAL_CHAR('s', window.push(0));
}

static void test_steps_between_wraps() {
    TEST_ASSERT_EQUAL_UINT16(3, activity::stepsBetween(100, 103));
    TEST_ASSERT_EQUAL_UINT16(0, activity::stepsBetween(7, 7));
    TEST_ASSERT_EQUAL_UINT16(4, activity::stepsBetween(65534, 2));
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_thresholds);
    RUN_TEST(test_pace_over_three_seconds);
    RUN_TEST(test_burst_of_the_step_counter_is_spread);
    RUN_TEST(test_unknown_second);
    RUN_TEST(test_steps_between_wraps);
    return UNITY_END();
}
