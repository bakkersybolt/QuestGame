#pragma once

#include <stdint.h>

// The provisional activity rule of the communicator (sprint 6): one code per second from the step pace over a
// window of WINDOW_S seconds. Sprint 7 replaces it with the calibrated recognition; the log format stays the same.
// Pure code without Arduino, tested natively in test/test_activity/.
namespace activity {

constexpr int WINDOW_S = 3;
constexpr float RUN_STEPS_PER_S = 2.5f;   // at least this pace: run
constexpr float WALK_STEPS_PER_S = 0.8f;  // at least this pace: walk; slower: still
constexpr int UNKNOWN_STEPS = -1;         // a second without a reading of the step counter

/** The code (contract ACTIVITY_*) for a pace in steps per second. */
char classify(float stepsPerSecond);

/** Steps between two readings of a cumulative 16-bit step counter (it wraps at 65536). */
uint16_t stepsBetween(uint16_t before, uint16_t now);

/**
 * The last WINDOW_S seconds. push() adds the steps of one second (UNKNOWN_STEPS without a reading) and returns its
 * code: '-' for an unknown second, otherwise the pace over the known seconds of the window (at most WINDOW_S).
 */
class Window {
public:
    char push(int steps);
    void reset();

private:
    int steps_[WINDOW_S] = {UNKNOWN_STEPS, UNKNOWN_STEPS, UNKNOWN_STEPS};
    int next_ = 0;
};

}  // namespace activity
