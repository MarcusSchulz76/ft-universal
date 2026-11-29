#include "SerialProtocol.h"

SerialProtocol::SerialProtocol(
    Stream& serial,
    UniversalInterface& interface,
    SequenceController& sequencer,
    MotorController& motorController
) : serial(serial),
    ft(interface),
    sequencer(sequencer),
    motorController(motorController){
}

void SerialProtocol::update() {


    if (!updateWatchdog()) {
        return;
    }
    if (state != State::WAIT_MAGIC_1 &&
        millis() - lastByteTime > PACKET_TIMEOUT_MS) {

        resetParser();
    }

    // Analoge Messung abgeschlossen?
    if (analogPending && !ft.isAnalogBusy()) {

        long value =
            analogCommand == 0x20
                ? ft.getAnalogX()
                : ft.getAnalogY();

        uint8_t data[4];

        writeUInt32(data, static_cast<uint32_t>(value));

        sendResponse(
            analogCommand,
            analogRequestId,
            value < 0
                ? ProtocolStatus::TIMEOUT
                : ProtocolStatus::OK,
            data,
            sizeof(data)
        );

        analogPending = false;
    }

    // Pro Aufruf maximal 16 Bytes verarbeiten,
    // damit der SequenceController Zeit bekommt.
    for (uint8_t i = 0;
         i < 16 && serial.available() > 0;
         i++) {

        int value = serial.read();

        if (value >= 0) {
            processByte(static_cast<uint8_t>(value));
        }
    }
}

void SerialProtocol::resetParser() {

    state = State::WAIT_MAGIC_1;
    payloadIndex = 0;
    crc = 0xFFFF;
}

void SerialProtocol::processByte(uint8_t value) {

    lastByteTime = millis();

    switch (state) {

        case State::WAIT_MAGIC_1:

            if (value == MAGIC_1) {
                state = State::WAIT_MAGIC_2;
            }

            break;

        case State::WAIT_MAGIC_2:

            if (value == MAGIC_2) {

                crc = 0xFFFF;
                state = State::READ_COMMAND;

            } else if (value != MAGIC_1) {

                resetParser();
            }

            break;

        case State::READ_COMMAND:

            command = value;
            crc = updateCrc(crc, value);
            state = State::READ_ID;

            break;

        case State::READ_ID:

            requestId = value;
            crc = updateCrc(crc, value);
            state = State::READ_LENGTH;

            break;

        case State::READ_LENGTH:

            payloadLength = value;
            payloadIndex = 0;

            crc = updateCrc(crc, value);

            if (payloadLength > MAX_PAYLOAD) {

                resetParser();

            } else {

                state = payloadLength == 0
                    ? State::READ_CRC_LOW
                    : State::READ_PAYLOAD;
            }

            break;

        case State::READ_PAYLOAD:

            payload[payloadIndex++] = value;
            crc = updateCrc(crc, value);

            if (payloadIndex >= payloadLength) {
                state = State::READ_CRC_LOW;
            }

            break;

        case State::READ_CRC_LOW:

            receivedCrc = value;
            state = State::READ_CRC_HIGH;

            break;

        case State::READ_CRC_HIGH:

            receivedCrc |=
                    static_cast<uint16_t>(value) << 8;

                if (receivedCrc == crc) {

                    resetWatchdog();       // NEU

                    handleCommand();
                }

                resetParser();

                break;
    }
}
void SerialProtocol::handleCommand() {

    auto cmd = static_cast<ProtocolCommand>(command);

    switch (cmd) {

        case ProtocolCommand::GET_INFO: {

            if (payloadLength != 0) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            const uint8_t info[] = {
                1,      // Protocol major
                1,      // Protocol minor
                1,      // Firmware major
                1,      // Firmware minor
                1,      // Universal Interface
                4,      // Motor outputs
                8,      // Digital inputs
                2,      // Analog inputs
                128     // Maximum sequence length
            };

            reply(
                ProtocolStatus::OK,
                info,
                sizeof(info)
            );

            return;
        }

        case ProtocolCommand::PING:

            reply(
                ProtocolStatus::OK,
                payload,
                payloadLength
            );

            return;

        case ProtocolCommand::WRITE_OUTPUTS:
        case ProtocolCommand::EXCHANGE: {

            if (payloadLength != 1) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            if (sequencer.isRunning() ||
                motorController.isActive() ||
                ft.isAnalogBusy()) {

                reply(ProtocolStatus::BUSY);
                return;
            }

            if (cmd == ProtocolCommand::EXCHANGE) {

                uint8_t inputs = ft.exchange(payload[0]);

                reply(
                    ProtocolStatus::OK,
                    &inputs,
                    1
                );

            } else {

                ft.writeOutputs(payload[0]);
                reply(ProtocolStatus::OK);
            }

            return;
        }

        case ProtocolCommand::READ_INPUTS: {

            if (payloadLength != 0) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            if (ft.isAnalogBusy()) {
                reply(ProtocolStatus::BUSY);
                return;
            }

            uint8_t inputs = ft.readInputs();

            reply(
                ProtocolStatus::OK,
                &inputs,
                1
            );

            return;
        }

        case ProtocolCommand::STOP_ALL:
        case ProtocolCommand::STOP_SEQUENCE:

            if (payloadLength != 0) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            // STOP hat Vorrang vor anderen Operationen.
            motorController.stopAll();
            sequencer.stop();

            if (analogPending) {

                sendResponse(
                    analogCommand,
                    analogRequestId,
                    ProtocolStatus::BUSY
                );

                analogPending = false;
            }

            reply(ProtocolStatus::OK);

            return;

        case ProtocolCommand::READ_ANALOG_X:
        case ProtocolCommand::READ_ANALOG_Y: {

            if (payloadLength != 0) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            if (analogPending ||
                ft.isAnalogBusy() ||
                sequencer.isRunning()) {

                reply(ProtocolStatus::BUSY);
                return;
            }

            bool started =
                cmd == ProtocolCommand::READ_ANALOG_X
                    ? ft.startAnalogX()
                    : ft.startAnalogY();

            if (!started) {
                reply(ProtocolStatus::BUSY);
                return;
            }

            analogPending = true;
            analogCommand = command;
            analogRequestId = requestId;

            // Antwort erfolgt nach der Messung
            // in update().

            return;
        }

        case ProtocolCommand::EXECUTE_SEQUENCE: {

            if (payloadLength < 11) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            if (sequencer.isRunning() ||
                motorController.isActive() ||
                ft.isAnalogBusy()) {

                reply(ProtocolStatus::BUSY);
                return;
            }

            uint32_t repeat = readUInt32(payload);

            uint32_t interval =
                readUInt32(payload + 4);

            uint16_t length =
                readUInt16(payload + 8);

            if (length == 0 ||
                length > 128 ||
                payloadLength != 10 + length) {

                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            bool started = sequencer.start(
                payload + 10,
                length,
                repeat,
                interval
            );

            reply(
                started
                    ? ProtocolStatus::OK
                    : ProtocolStatus::INVALID_PARAM
            );

            return;
        }

        case ProtocolCommand::SEQUENCE_STATUS: {

            if (payloadLength != 0) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            uint8_t data[5];

            data[0] = sequencer.isRunning() ? 1 : 0;

            writeUInt32(
                data + 1,
                sequencer.getExecutedSteps()
            );

            reply(
                ProtocolStatus::OK,
                data,
                sizeof(data)
            );

            return;
        }
        case ProtocolCommand::SET_MOTOR: {

            if (payloadLength != 3) {
                reply(ProtocolStatus::INVALID_LENGTH);
                return;
            }

            if (sequencer.isRunning() || ft.isAnalogBusy()) {
                reply(ProtocolStatus::BUSY);
                return;
            }

            uint8_t motor = payload[0];
            uint8_t direction = payload[1];
            uint8_t speed = payload[2];

            // Set motor state
            reply(
                motorController.setMotor(motor, direction, speed)
                    ? ProtocolStatus::OK
                    : ProtocolStatus::INVALID_PARAM
            );
            return;
        }

        default:

            reply(ProtocolStatus::UNKNOWN_COMMAND);

            return;
    }
}

void SerialProtocol::reply(
    ProtocolStatus status,
    const uint8_t* data,
    uint8_t length
) {

    sendResponse(
        command,
        requestId,
        status,
        data,
        length
    );
}

void SerialProtocol::sendResponse(
    uint8_t cmd,
    uint8_t id,
    ProtocolStatus status,
    const uint8_t* data,
    uint8_t length
) {

    uint8_t header[] = {
        static_cast<uint8_t>(cmd | 0x80),
        id,
        static_cast<uint8_t>(length + 1),
        static_cast<uint8_t>(status)
    };

    uint16_t checksum = 0xFFFF;

    for (uint8_t value : header) {
        checksum = updateCrc(checksum, value);
    }

    for (uint8_t i = 0; i < length; i++) {
        checksum = updateCrc(checksum, data[i]);
    }

    serial.write(MAGIC_1);
    serial.write(MAGIC_2);

    serial.write(header, sizeof(header));

    if (length > 0) {
        serial.write(data, length);
    }

    serial.write(
        static_cast<uint8_t>(checksum & 0xFF)
    );

    serial.write(
        static_cast<uint8_t>(checksum >> 8)
    );
}

uint16_t SerialProtocol::updateCrc(
    uint16_t crc,
    uint8_t value
) {

    crc ^= static_cast<uint16_t>(value) << 8;

    for (uint8_t i = 0; i < 8; i++) {

        if (crc & 0x8000) {

            crc = (crc << 1) ^ 0x1021;

        } else {

            crc <<= 1;
        }
    }

    return crc;
}

uint16_t SerialProtocol::readUInt16(
    const uint8_t* data
) {

    return
        static_cast<uint16_t>(data[0]) |
        (static_cast<uint16_t>(data[1]) << 8);
}

uint32_t SerialProtocol::readUInt32(
    const uint8_t* data
) {

    return
        static_cast<uint32_t>(data[0]) |
        (static_cast<uint32_t>(data[1]) << 8) |
        (static_cast<uint32_t>(data[2]) << 16) |
        (static_cast<uint32_t>(data[3]) << 24);
}

void SerialProtocol::writeUInt32(
    uint8_t* data,
    uint32_t value
) {

    data[0] = value & 0xFF;
    data[1] = (value >> 8) & 0xFF;
    data[2] = (value >> 16) & 0xFF;
    data[3] = (value >> 24) & 0xFF;
}

void SerialProtocol::resetWatchdog() {

    lastValidPacketTime = millis();

    watchdogArmed = true;
}

bool SerialProtocol::updateWatchdog() {

    if (!watchdogArmed) {
        return true;
    }

    if (millis() - lastValidPacketTime
        >= WATCHDOG_TIMEOUT_MS) {

        // Analoge Messung erst abschließen,
        // da die Signalleitungen geteilt werden.
        if (ft.isAnalogBusy()) {
            return false;
        }

        motorController.stopAll();
        sequencer.stop();

        watchdogArmed = false;
    }

    return true;
}