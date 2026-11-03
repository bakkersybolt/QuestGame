// Native tests of the keypad ladder: `pio test -e native`.
#include <unity.h>

#include "keypad_ladder.h"

using namespace keypad_ladder;

void setUp() {}
void tearDown() {}

static void test_decode_levels() {
    TEST_ASSERT_EQUAL(0, decode(3300));
    TEST_ASSERT_EQUAL(0, decode(2600));
    TEST_ASSERT_EQUAL(1, decode(0));
    TEST_ASSERT_EQUAL(1, decode(120));
    TEST_ASSERT_EQUAL(2, decode(600));
    TEST_ASSERT_EQUAL(3, decode(1050));
    TEST_ASSERT_EQUAL(4, decode(1650));
    TEST_ASSERT_EQUAL(4, decode(2400));
}

static void test_debounce() {
    Debouncer d(30);
    TEST_ASSERT_FALSE(d.update(2, 0));
    TEST_ASSERT_FALSE(d.update(2, 20));
    TEST_ASSERT_TRUE(d.update(2, 31));
    TEST_ASSERT_EQUAL(2, d.key());
    TEST_ASSERT_FALSE(d.update(2, 40));  // no change
    // a short glitch is ignored
    TEST_ASSERT_FALSE(d.update(4, 50));
    TEST_ASSERT_FALSE(d.update(2, 55));
    TEST_ASSERT_FALSE(d.update(2, 100));
    TEST_ASSERT_EQUAL(2, d.key());
    // release
    TEST_ASSERT_FALSE(d.update(0, 200));
    TEST_ASSERT_TRUE(d.update(0, 240));
    TEST_ASSERT_EQUAL(0, d.key());
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_decode_levels);
    RUN_TEST(test_debounce);
    return UNITY_END();
}
