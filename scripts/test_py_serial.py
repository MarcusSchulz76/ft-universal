import serial
import time
import struct
import binascii

with serial.Serial("/dev/cu.usbserial-140", 115200, timeout=2) as port:
    time.sleep(2)
    port.reset_input_buffer()

    phases = bytes([0x05, 0x06, 0x0A, 0x09])

    payload = struct.pack(
        "<IIH",
        100,          # Wiederholungen
        3000,         # Intervall in µs
        len(phases)
     ) + phases

    body = bytes([0x30, 0x01, len(payload)]) + payload
    crc = binascii.crc_hqx(body, 0xFFFF)

    packet = b"\xAA\x55" + body + struct.pack("<H", crc)

    print("TX:", packet.hex(" "))

    port.write(packet)

    response = port.read(8)
    print("RX:", response.hex(" "))

    time.sleep(3)

    print("RX:", response.hex(" "))