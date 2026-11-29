#include "SequenceController.h"
#include <string.h>

SequenceController::SequenceController(
    UniversalInterface& interface
) : ft(interface) {
}

bool SequenceController::start(
    const uint8_t* data,
    uint16_t length,
    uint32_t repeat,
    uint32_t interval
) {

    if (running ||
        data == nullptr ||
        length == 0 ||
        length > MAX_SEQUENCE_LENGTH ||
        repeat == 0 ||
        interval < MIN_INTERVAL_US) {

        return false;
    }

    memcpy(sequence, data, length);

    sequenceLength = length;
    sequenceIndex = 0;

    remainingRepeats = repeat;
    intervalUs = interval;

    executedSteps = 0;

    lastStepTime = micros() - intervalUs;

    running = true;

    return true;
}

void SequenceController::update() {

    if (!running) {
        return;
    }

    if (ft.isAnalogBusy()) {
        return;
    }

    uint32_t now = micros();

    if (now - lastStepTime < intervalUs) {
        return;
    }

    lastStepTime = now;

    ft.writeOutputs(sequence[sequenceIndex]);

    executedSteps++;
    sequenceIndex++;

    if (sequenceIndex >= sequenceLength) {

        sequenceIndex = 0;

        remainingRepeats--;

        if (remainingRepeats == 0) {

            running = false;
        }
    }
}

void SequenceController::stop() {

    running = false;

    ft.stopAll();
}

bool SequenceController::isRunning() const {

    return running;
}

uint32_t SequenceController::getExecutedSteps() const {

    return executedSteps;
}
