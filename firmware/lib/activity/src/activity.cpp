#include "activity.h"

#include "contract.h"

namespace activity {

char classify(float stepsPerSecond) {
    if (stepsPerSecond >= RUN_STEPS_PER_S) return contract::ACTIVITY_RUN;
    if (stepsPerSecond >= WALK_STEPS_PER_S) return contract::ACTIVITY_WALK;
    return contract::ACTIVITY_STILL;
}

uint16_t stepsBetween(uint16_t before, uint16_t now) {
    return static_cast<uint16_t>(now - before);
}

char Window::push(int steps) {
    steps_[next_] = steps < 0 ? UNKNOWN_STEPS : steps;
    next_ = (next_ + 1) % WINDOW_S;
    if (steps < 0) {
        return contract::ACTIVITY_UNKNOWN;
    }
    int total = 0;
    int known = 0;
    for (int value : steps_) {
        if (value >= 0) {
            total += value;
            known++;
        }
    }
    return classify(static_cast<float>(total) / static_cast<float>(known));
}

void Window::reset() {
    for (int& value : steps_) value = UNKNOWN_STEPS;
    next_ = 0;
}

}  // namespace activity
