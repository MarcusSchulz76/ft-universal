constexpr byte DATA_OUT = 11;
constexpr byte DATA_IN  = 12;
constexpr byte CLOCK    = 13;
constexpr byte LOAD_OUT = 8;
constexpr byte LOAD_IN  = 9;

constexpr int CLOCK_DELAY = 100;

void pulseClock() {
    digitalWrite(CLOCK, HIGH);
    delayMicroseconds(CLOCK_DELAY);
    digitalWrite(CLOCK, LOW);
    delayMicroseconds(CLOCK_DELAY);
}

byte readInputs() {

    byte inputs = 0;

    digitalWrite(LOAD_OUT, LOW);
    digitalWrite(CLOCK, LOW);

    // Eingangszustände übernehmen
    digitalWrite(LOAD_IN, HIGH);
    delayMicroseconds(CLOCK_DELAY);

    pulseClock();

    digitalWrite(LOAD_IN, LOW);
    delayMicroseconds(CLOCK_DELAY);

    // E8 bis E1 einlesen
    for (int bit = 7; bit >= 0; bit--) {

        bool value = !digitalRead(DATA_IN);

        bitWrite(inputs, bit, value);

        pulseClock();
    }

    return inputs;
}

void writeOutputs(byte outputs) {

    digitalWrite(LOAD_OUT, LOW);

    for (int bit = 7; bit >= 0; bit--) {

        digitalWrite(CLOCK, LOW);
        digitalWrite(DATA_OUT, bitRead(outputs, bit));

        delay(1);

        digitalWrite(CLOCK, HIGH);

        delay(1);
    }

    digitalWrite(LOAD_OUT, HIGH);
    delay(1);
    digitalWrite(LOAD_OUT, LOW);
    digitalWrite(CLOCK, LOW);
}

void setup() {

    Serial.begin(115200);

    pinMode(DATA_OUT, OUTPUT);
    pinMode(DATA_IN, INPUT_PULLUP);
    pinMode(CLOCK, OUTPUT);
    pinMode(LOAD_OUT, OUTPUT);
    pinMode(LOAD_IN, OUTPUT);

    digitalWrite(LOAD_IN, LOW);

    writeOutputs(0x00);

    Serial.println("FT Input Test");
}

void loop() {

    byte inputs = readInputs();

    for (int i = 0; i < 8; i++) {
        Serial.print("E");
        Serial.print(i + 1);
        Serial.print("=");
        Serial.print(bitRead(inputs, i));
        Serial.print(" ");
    }

    Serial.println();

    delay(100);
}
