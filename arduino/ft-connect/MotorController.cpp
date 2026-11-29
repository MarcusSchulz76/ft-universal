#include "MotorController.h"

MotorController::MotorController(
    UniversalInterface& interface
) : interface(interface) {
}


bool MotorController::setMotor(
    uint8_t motor,
    uint8_t direction,
    uint8_t speed
) {

    if (motor < 1 || motor > MOTOR_COUNT) {
        return false;
    }

    if (speed > 100 || speed % 25 != 0) {
        return false;
    }

    if (direction > 0b10) {
        return false;
    }
    motors[motor - 1].direction = direction;
    motors[motor - 1].speed = speed;

    active=true;
    return true;
}


void MotorController::forward(uint8_t motor, uint8_t speed) {
    setMotor(motor, 0x01,speed);
}


void MotorController::reverse(uint8_t motor, uint8_t speed) {
    setMotor(motor, 0x02,speed);
}


void MotorController::stop(uint8_t motor) {
    setMotor(motor, 0x00,0);
}


void MotorController::stopAll() {
        for (auto& motor : motors) {
          motor.speed=0;
          motor.direction=0;
        }
    active=false;
}


uint8_t MotorController::update() {

    if (!active || interface.isAnalogBusy()) {
        return currentInputs;
    }

    uint32_t now = micros();

    if (now - lastUpdate < PWM_INTERVAL_US) {
        return currentInputs;
    }
    lastUpdate = now;
    uint8_t outputs = 0;

    for (uint8_t i = 0; i < MOTOR_COUNT; i++) {
        const MotorState& motor = motors[i];

        uint8_t activePhases = motor.speed / 25;

        if (phase < activePhases) {
            outputs |= motor.direction << (i * 2);
        }
    }
    currentInputs = interface.exchange(outputs);
    phase = (phase + 1) % 4;

    return currentInputs;
}

bool MotorController::isActive() const {
    return active;
}