#include "UniversalInterface.h"
#include "SequenceController.h"
#include "MotorController.h"
#include "SerialProtocol.h"

UniversalInterface ft;

SequenceController sequencer(ft);
MotorController motorController(ft);

SerialProtocol protocol(
    Serial,
    ft,
    sequencer,
    motorController
);

void setup() {
    Serial.begin(115200);

    ft.begin();
    ft.stopAll();
}

void loop() {
    ft.updateAnalog();

    protocol.update();

    sequencer.update();
    motorController.update();

    ft.update();
}