#include "UniversalInterface.h"

void UniversalInterface::begin() {

    pinMode(DATA_IN, INPUT);

    pinMode(DATA_OUT, OUTPUT);
    pinMode(CLOCK, OUTPUT);
    pinMode(LOAD_OUT, OUTPUT);
    pinMode(LOAD_IN, OUTPUT);

    digitalWrite(TRIGGER_X, HIGH);
    digitalWrite(TRIGGER_Y, HIGH);

    pinMode(TRIGGER_X, OUTPUT);
    pinMode(TRIGGER_Y, OUTPUT);

    digitalWrite(DATA_OUT, LOW);
    digitalWrite(CLOCK, LOW);
    digitalWrite(LOAD_OUT, LOW);
    digitalWrite(LOAD_IN, LOW);

    stopAll();
}


void UniversalInterface::pulseClock() {

    digitalWrite(CLOCK, HIGH);

    delayMicroseconds(CLOCK_DELAY);

    digitalWrite(CLOCK, LOW);

    delayMicroseconds(CLOCK_DELAY);
}


void UniversalInterface::writeOutputs(uint8_t outputs) {

    digitalWrite(LOAD_OUT, LOW);

    for (int bit = 7; bit >= 0; bit--) {

        digitalWrite(CLOCK, LOW);
        digitalWrite(DATA_OUT, bitRead(outputs, bit));

        delayMicroseconds(2);

        digitalWrite(CLOCK, HIGH);

        delayMicroseconds(100);
    }

    digitalWrite(LOAD_OUT, HIGH);

    delayMicroseconds(100);

    digitalWrite(LOAD_OUT, LOW);
    digitalWrite(CLOCK, LOW);
    currentOutputs = outputs;
    lastOutputUpdate = millis();
}


uint8_t UniversalInterface::readInputs() {

    uint8_t inputs = 0;

    digitalWrite(LOAD_OUT, LOW);
    digitalWrite(CLOCK, LOW);

    digitalWrite(LOAD_IN, HIGH);

    delayMicroseconds(CLOCK_DELAY);

    pulseClock();

    digitalWrite(LOAD_IN, LOW);

    delayMicroseconds(CLOCK_DELAY);

    for (int bit = 7; bit >= 0; bit--) {

        bitWrite(inputs, bit, !digitalRead(DATA_IN));

        pulseClock();
    }

    return inputs;
}


uint8_t UniversalInterface::exchange(uint8_t outputs) {
    uint8_t inputs = 0;

       digitalWrite(LOAD_OUT, LOW);
       digitalWrite(CLOCK, LOW);

       // Digitale Eingänge ins Schieberegister übernehmen
       digitalWrite(LOAD_IN, HIGH);
       delayMicroseconds(CLOCK_DELAY);

       pulseClock();

       digitalWrite(LOAD_IN, LOW);
       delayMicroseconds(CLOCK_DELAY);

       // Gleichzeitig Eingänge lesen und Ausgänge schreiben
       for (int bit = 7; bit >= 0; bit--) {

           digitalWrite(CLOCK, LOW);

           bitWrite(inputs, bit, !digitalRead(DATA_IN));
           digitalWrite(DATA_OUT, bitRead(outputs, bit));

           delayMicroseconds(2);

           digitalWrite(CLOCK, HIGH);
           delayMicroseconds(100);
       }

       // Neue Ausgänge übernehmen
       digitalWrite(LOAD_OUT, HIGH);
       delayMicroseconds(100);
       digitalWrite(LOAD_OUT, LOW);
       digitalWrite(CLOCK, LOW);
       currentOutputs = outputs;
       lastOutputUpdate = millis();
       return inputs;
}



void UniversalInterface::clearInputRegister() {

    digitalWrite(LOAD_OUT, LOW);
    digitalWrite(LOAD_IN, LOW);

    for (uint8_t i = 0; i < 8; i++) {
        pulseClock();
    }
}


long UniversalInterface::readAnalog(uint8_t trigger) {

   // clearInputRegister();

    digitalWrite(TRIGGER_X, HIGH);
    digitalWrite(TRIGGER_Y, HIGH);

    digitalWrite(trigger, LOW);

    unsigned long start = micros();

    digitalWrite(trigger, HIGH);

    while (digitalRead(DATA_IN) == LOW) {

        if (micros() - start >= ANALOG_TIMEOUT) {
            return -1;
        }
    }

    return micros() - start;
}


long UniversalInterface::readAnalogX() {

    return readAnalog(TRIGGER_X);
}


long UniversalInterface::readAnalogY() {

    return readAnalog(TRIGGER_Y);
}


void UniversalInterface::stopAll() {

    writeOutputs(0x00);
}

bool UniversalInterface::startAnalog(uint8_t trigger) {

    if (isAnalogBusy()) {
        return false;
    }

    clearInputRegister();

    digitalWrite(TRIGGER_X, HIGH);
    digitalWrite(TRIGGER_Y, HIGH);

    analogTrigger = trigger;

    digitalWrite(trigger, LOW);

    analogStart = micros();

    digitalWrite(trigger, HIGH);

    analogState = AnalogState::MEASURING;

    return true;
}


bool UniversalInterface::startAnalogX() {
    return startAnalog(TRIGGER_X);
}


bool UniversalInterface::startAnalogY() {
    return startAnalog(TRIGGER_Y);
}


bool UniversalInterface::isAnalogBusy() {
    return analogState == AnalogState::MEASURING;
}


void UniversalInterface::updateAnalog() {

    if (!isAnalogBusy()) {
        return;
    }

    unsigned long elapsed = micros() - analogStart;

    long result;

    if (digitalRead(DATA_IN) == HIGH) {

        result = elapsed;

    } else if (elapsed >= ANALOG_TIMEOUT) {

        result = -1;

    } else {

        return;
    }

    if (analogTrigger == TRIGGER_X) {
        analogX = result;
    } else {
        analogY = result;
    }

    analogState = AnalogState::IDLE;
}


long UniversalInterface::getAnalogX() {
    return analogX;
}


long UniversalInterface::getAnalogY() {
    return analogY;
}

void UniversalInterface::update() {

    if (isAnalogBusy()) {
        return;
    }

    if (millis() - lastOutputUpdate >= OUTPUT_REFRESH_MS) {
        writeOutputs(currentOutputs);
    }
}