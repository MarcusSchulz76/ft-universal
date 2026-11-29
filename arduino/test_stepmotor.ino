constexpr byte DATA_OUT = 11;
constexpr byte DATA_IN  = 12;
constexpr byte CLOCK    = 13;
constexpr byte LOAD_OUT = 8;
constexpr byte LOAD_IN  = 9;

const byte phases[] = {
    0x05,
    0x06,
    0x0A,
    0x09
};

constexpr int STEP_DELAY = 10;

int phase = 0;

void writeOutputs(byte outputs) {

    digitalWrite(LOAD_OUT, LOW);

    for (int bit = 7; bit >= 0; bit--) {

        digitalWrite(CLOCK, LOW);
        digitalWrite(DATA_OUT, bitRead(outputs, bit));
        delayMicroseconds(100);

        digitalWrite(CLOCK, HIGH);
        delayMicroseconds(100);
    }

    digitalWrite(LOAD_OUT, HIGH);
    delayMicroseconds(100);
    digitalWrite(LOAD_OUT, LOW);
    digitalWrite(CLOCK, LOW);
}

void moveStepper(int steps, int direction) {

    for (int i = 0; i < steps; i++) {

        phase = (phase + direction + 4) % 4;

        writeOutputs(phases[phase]);

        delay(STEP_DELAY);
    }

    // Wicklungen abschalten
    writeOutputs(0x00);
}

void setup() {

    Serial.begin(115200);

    pinMode(DATA_OUT, OUTPUT);
    pinMode(DATA_IN, INPUT);
    pinMode(CLOCK, OUTPUT);
    pinMode(LOAD_OUT, OUTPUT);
    pinMode(LOAD_IN, OUTPUT);

    digitalWrite(LOAD_IN, LOW);

    writeOutputs(0x00);

    Serial.println("FT Stepper ready");
}

void loop() {

    Serial.println("Forward");

    moveStepper(200, 1);

    delay(2000);

    Serial.println("Reverse");

    moveStepper(200, -1);

    delay(2000);
}
