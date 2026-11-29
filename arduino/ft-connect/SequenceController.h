#ifndef SEQUENCE_CONTROLLER_H
#define SEQUENCE_CONTROLLER_H

#include <Arduino.h>
#include "UniversalInterface.h"

class SequenceController {

public:

    explicit SequenceController(UniversalInterface& interface);

    bool start(
        const uint8_t* sequence,
        uint16_t length,
        uint32_t repeat,
        uint32_t intervalUs
    );

    void update();

    void stop();

    bool isRunning() const;

    uint32_t getExecutedSteps() const;

private:

    static constexpr uint16_t MAX_SEQUENCE_LENGTH = 128;
    static constexpr uint32_t MIN_INTERVAL_US = 2000;

    UniversalInterface& ft;

    uint8_t sequence[MAX_SEQUENCE_LENGTH];

    uint16_t sequenceLength = 0;
    uint16_t sequenceIndex = 0;

    uint32_t remainingRepeats = 0;
    uint32_t intervalUs = 0;
    uint32_t lastStepTime = 0;
    uint32_t executedSteps = 0;

    bool running = false;
};

#endif