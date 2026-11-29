#ifndef UNIVERSAL_INTERFACE_H
#define UNIVERSAL_INTERFACE_H

#include <Arduino.h>

class UniversalInterface {

public:

    void begin();

    void writeOutputs(uint8_t outputs);

    void update();

    uint8_t readInputs();

    uint8_t exchange(uint8_t outputs);

    long readAnalogX();

    long readAnalogY();

    void stopAll();

    bool startAnalogX();
    bool startAnalogY();

    void updateAnalog();

    bool isAnalogBusy();

    long getAnalogX();
    long getAnalogY();

private:

    static constexpr uint8_t DATA_OUT  = 11;
    static constexpr uint8_t DATA_IN   = 12;
    static constexpr uint8_t CLOCK     = 13;
    static constexpr uint8_t LOAD_OUT  = 8;
    static constexpr uint8_t LOAD_IN   = 9;
    static constexpr uint8_t TRIGGER_X = 6;
    static constexpr uint8_t TRIGGER_Y = 7;

    static constexpr uint16_t CLOCK_DELAY = 2;

    static constexpr unsigned long ANALOG_TIMEOUT = 30000;
    static constexpr uint8_t OUTPUT_REFRESH_MS = 100;

    uint8_t currentOutputs = 0;
    uint32_t lastOutputUpdate = 0;


    void pulseClock();

    void clearInputRegister();

    long readAnalog(uint8_t trigger);

    enum class AnalogState : uint8_t {
        IDLE,
        MEASURING
    };

    AnalogState analogState = AnalogState::IDLE;

    uint8_t analogTrigger = 0;

    unsigned long analogStart = 0;

    long analogX = -1;
    long analogY = -1;

    bool startAnalog(uint8_t trigger);
};

#endif
