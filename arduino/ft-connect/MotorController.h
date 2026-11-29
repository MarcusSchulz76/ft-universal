#pragma once

#include <Arduino.h>
#include "UniversalInterface.h"

class MotorController {

public:

    MotorController(UniversalInterface& interface);

    void forward(uint8_t motor, uint8_t speed = 100);
    void reverse(uint8_t motor, uint8_t speed = 100);
    void stop(uint8_t motor);
    void stopAll();

    uint8_t update();

    bool setMotor(uint8_t motor, uint8_t direction,uint8_t speed);
    bool isActive() const;
private:

    static constexpr uint16_t PWM_INTERVAL_US = 2500;
    static constexpr uint8_t MOTOR_COUNT = 4;
    UniversalInterface& interface;
    uint32_t lastUpdate = 0;
    uint8_t phase = 0;
    uint8_t currentInputs = 0;
    bool active = false;

    struct MotorState {
        uint8_t direction = 0;
        uint8_t speed = 0;
    };
    MotorState motors[MOTOR_COUNT];

};