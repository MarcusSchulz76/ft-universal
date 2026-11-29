#ifndef SERIAL_PROTOCOL_H
#define SERIAL_PROTOCOL_H

#include <Arduino.h>
#include "UniversalInterface.h"
#include "SequenceController.h"
#include "MotorController.h"

enum class ProtocolCommand : uint8_t {
    GET_INFO         = 0x01,
    PING             = 0x02,

    WRITE_OUTPUTS    = 0x10,
    READ_INPUTS      = 0x11,
    EXCHANGE         = 0x12,
    STOP_ALL         = 0x13,
    SET_MOTOR         = 0x14,

    READ_ANALOG_X    = 0x20,
    READ_ANALOG_Y    = 0x21,

    EXECUTE_SEQUENCE = 0x30,
    STOP_SEQUENCE    = 0x31,
    SEQUENCE_STATUS  = 0x32
};

enum class ProtocolStatus : uint8_t {
    OK              = 0x00,
    UNKNOWN_COMMAND = 0x01,
    INVALID_LENGTH  = 0x02,
    INVALID_PARAM   = 0x03,
    BUSY            = 0x04,
    TIMEOUT         = 0x05
};

class SerialProtocol {

public:

    SerialProtocol(
        Stream& serial,
        UniversalInterface& interface,
        SequenceController& sequencer,
        MotorController& motorController
    );

    void update();

private:

    static constexpr uint8_t MAGIC_1 = 0xAA;
    static constexpr uint8_t MAGIC_2 = 0x55;

    static constexpr uint8_t MAX_PAYLOAD = 160;

    static constexpr uint32_t PACKET_TIMEOUT_MS = 100;

    enum class State : uint8_t {
        WAIT_MAGIC_1,
        WAIT_MAGIC_2,
        READ_COMMAND,
        READ_ID,
        READ_LENGTH,
        READ_PAYLOAD,
        READ_CRC_LOW,
        READ_CRC_HIGH
    };

    Stream& serial;
    UniversalInterface& ft;
    SequenceController& sequencer;
    MotorController& motorController;

    State state = State::WAIT_MAGIC_1;

    uint8_t command = 0;
    uint8_t requestId = 0;
    uint8_t payloadLength = 0;
    uint8_t payloadIndex = 0;

    uint8_t payload[MAX_PAYLOAD];

    uint16_t crc = 0xFFFF;
    uint16_t receivedCrc = 0;

    uint32_t lastByteTime = 0;

    bool analogPending = false;
    uint8_t analogCommand = 0;
    uint8_t analogRequestId = 0;

    void processByte(uint8_t value);
    void handleCommand();
    void resetParser();

    void sendResponse(
        uint8_t cmd,
        uint8_t id,
        ProtocolStatus status,
        const uint8_t* data = nullptr,
        uint8_t length = 0
    );

    void reply(
        ProtocolStatus status,
        const uint8_t* data = nullptr,
        uint8_t length = 0
    );

    static uint16_t updateCrc(
        uint16_t crc,
        uint8_t value
    );

    static uint16_t readUInt16(
        const uint8_t* data
    );

    static uint32_t readUInt32(
        const uint8_t* data
    );

    static void writeUInt32(
        uint8_t* data,
        uint32_t value
    );

    static constexpr uint32_t WATCHDOG_TIMEOUT_MS = 2000;

    uint32_t lastValidPacketTime = 0;

    bool watchdogArmed = false;

    void resetWatchdog();

    bool updateWatchdog();
};

#endif