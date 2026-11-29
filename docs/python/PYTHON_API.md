# Python API

> Stand: 29. November 2026. Abgeglichen mit den Python-Quellen und Skripten aus dem bereitgestellten Archiv. **Nicht** gegen laufende Hardware getestet. `pyproject.toml` und `tests/` waren nicht im Archiv enthalten; Installations- und Testbefehle müssen daher im vollständigen Repository geprüft werden.

## Überblick

Das Projekt bietet zwei getrennte Wege zur Kommunikation mit fischertechnik-Hardware:

- **DFTP / Arduino:** `DorfmadeSerialTransport` → `DftpProtocol` → `DftpUniversalInterface`. Der Arduino übernimmt die zeitkritische Steuerung des Universal Interface.
- **Knobloch / USB (Legacy):** `KnoblochUsbTransport` → `KnoblochProtocol` → `KnoblochUniversalInterface` für Robo Interface bzw. Robo Connect Box.

Die Transportklassen implementieren `Transport` mit `open()`, `close()`, `write(data)` und `read(size)`. Die Protokolle sind **nicht** austauschbar: DFTP gehört zum Serial-Transport, Knobloch zum USB-Transport.

## Installation und Anschluss

Mit Python 3 (bisher Python 3.13 genutzt) im vollständigen Projektverzeichnis:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Der letzte Befehl setzt die passende Paketkonfiguration im vollständigen Repository voraus. Der DFTP-Transport verwendet `pyserial`, der Knobloch-Transport `pyusb`. Für Tests gegebenenfalls die Projekt-Entwicklungsabhängigkeiten installieren. Den tatsächlichen Geräteport prüfen (Mac beispielsweise `/dev/cu.usbserial-*`, Raspberry Pi `/dev/ttyUSB0` oder `/dev/ttyACM0`).

`DorfmadeSerialTransport(port, baudrate=115200)` öffnet die Verbindung mit `timeout=1`, `write_timeout=1`, wartet nach dem Öffnen zwei Sekunden auf einen möglichen Arduino-Reset und leert den Eingabepuffer. Beide konkreten Transporte sind als Kontextmanager verwendbar.

## Einstieg mit DFTP

```python
from fischertechnik.interface.dftp_universal_interface import DftpUniversalInterface
from fischertechnik.protocol.dorfmade.dftp_protocol import DftpProtocol
from fischertechnik.sensor.analog_channel import AnalogChannel
from fischertechnik.transport.dorfmade_serial_transport import DorfmadeSerialTransport

PORT = "/dev/cu.usbserial-140"  # anpassen

with DorfmadeSerialTransport(PORT) as transport:
    protocol = DftpProtocol(transport)
    print(protocol.get_info())

    interface = DftpUniversalInterface(protocol)
    interface.start()
    try:
        print("I1:", interface.read_digital(1))
        print("EX (Rohwert):", interface.read_analog(AnalogChannel.EX))
        interface.motor(1).forward(50)
        # Bewegung nur mit beaufsichtigter, sicherer Mechanik ausführen.
    finally:
        interface.stop()
```

`start()` sendet zuerst PING und STOP_ALL und startet anschließend einen Heartbeat-Thread (PING ungefähr alle 500 ms). `stop()` beendet den Thread und versucht STOP_ALL. Bei einem Verbindungsfehler kann das Abschalten fehlschlagen: Motorstrom bei Gefahr separat unterbrechen. `start()` darf nicht erneut bei laufendem Interface aufgerufen werden.

## DftpProtocol – Low-Level-API

| Methode | Ergebnis / Hinweise |
|---|---|
| `ping(payload=b"")` | Antwortdaten als `bytes` |
| `get_info()` | `DftpDeviceInfo` mit Protokoll-/Firmwareversion, Interface-Typ und Hardwarekapazitäten |
| `write_outputs(outputs)` | Ausgangsbyte `0…255`; keine Rückgabedaten |
| `exchange(outputs)` | Sendet Ausgangsbyte, liefert Eingangsbyte als `int` |
| `read_inputs()` | Digitale Eingänge als Bitmaske `int` |
| `read_analog_x()` / `read_analog_y()` | Vorzeichenbehafteter 32-Bit-Rohwert (`int`), in der bisherigen Dokumentation als µs beschrieben |
| `set_motor(motor, direction, speed=100)` | Motor `1…4`; Richtung `0=STOP`, `1=FORWARD`, `2=BACKWARD`; Geschwindigkeit nur `0, 25, 50, 75, 100` |
| `execute_sequence(sequence, repeats, interval_us)` | `sequence` von 1 bis 128 Bytes, Wiederholungen `1…0xFFFFFFFF`, Intervall mindestens `2000` µs |
| `sequence_status()` | `DftpSequenceStatus` mit `running` und `executed_steps` |
| `stop_sequence()` | Stoppt Sequencer |
| `stop_all()` | STOP_ALL-Befehl |

Die `DftpProtocol`-Instanz verwaltet die Request-ID und sperrt jeweils die gesamte Anfrage inklusive Antwort. Das Paketformat wird in `DftpPacket` codiert/decodiert; Antworten werden anhand Response-Bit, Request-ID, Kommando und Status geprüft. **Bewegungsbefehle werden bei mehrdeutiger Antwort nicht automatisch wiederholt.**

## DftpUniversalInterface – High-Level-API

| Methode | Ergebnis / Verhalten |
|---|---|
| `start()` / `stop()` | Verbindung initialisieren bzw. Heartbeat und Motoren stoppen |
| `motor(number)` | `Motor` für M1–M4 (Nummern `1…4`) |
| `set_motor(number, direction, speed=100)` | Motor ansteuern; nur freigegebene Geschwindigkeitsstufen |
| `stop_all()` | Alle Motoren stoppen |
| `read_digital(number)` | `bool` für Eingänge `1…8` |
| `read_analog(channel)` | `int` für `AnalogChannel.EX` oder `.EY` |
| `execute_sequence(sequence, repeat=1, interval_us=2500)` | Sequenz ausführen; Parametername hier **`repeat`**, beim Protokoll **`repeats`** |
| `sequence_status()` | `DftpSequenceStatus` |
| `stop_sequence()` | Sequenz anhalten |

Für die Analogkanäle gelten `AnalogChannel.EX = 1`, `AnalogChannel.EY = 2`. Die analogen Werte sind **Rohwerte**: Eine Umrechnung in physikalische Größen erfordert Sensorkalibrierung.

### Motor- und Sensorklassen

- `Motor.forward(speed=100)`, `backward(speed=100)`, `stop()`, `get_direction()`; `MotorDirection` kennt `STOP`, `FORWARD`, `BACKWARD`.
- `DigitalInput(interface, number).read()` delegiert an `interface.read_digital(number)`.
- `AnalogInput(interface, channel).read()` delegiert an `interface.read_analog(channel)`.
- `TemperatureSensor(analog_input, r0=1500.0, beta=3900.0, t0=25.0)` bietet `read_raw()`, `read_resistance()` und `read()` in °C. **Experimentell:** Die Widerstandsumrechnung `raw * 5000 / 1023` ist im Code ausdrücklich als vorläufige Annahme gekennzeichnet; nicht als kalibrierte Temperaturmessung verwenden.

Beispiel für einen digitalen Sensor:

```python
from fischertechnik.sensor.digital_input import DigitalInput

sensor = DigitalInput(interface, 1)
print(sensor.read())
```

Für DFTP existieren aktuell **keine** `interface.digital()`- oder `interface.analog()`-Fabrikmethoden; diese gibt es in der separaten Legacy-Klasse `KnoblochUniversalInterface`.

## Sequencer

```python
import time

phases = bytes([0x05, 0x06, 0x0A, 0x09])
interface.execute_sequence(phases, repeat=100, interval_us=2500)

while interface.sequence_status().running:
    time.sleep(0.1)

interface.stop_all()
```

Diese Phasenfolge ist nur für entsprechend verdrahtete Schrittmotoren geeignet. Das Interface muss bereits gestartet sein. Während einer laufenden Sequenz keine konkurrierenden Motorkommandos senden. Das Skript `scripts/dftp_sequence_demo.py` nutzt stattdessen die Low-Level-Methode `protocol.execute_sequence(..., repeats=..., interval_us=...)`.

## Legacy: Knobloch USB

`KnoblochUsbTransport(DeviceType.ROBO_CONNECT_BOX)` bzw. `DeviceType.ROBO_INTERFACE` öffnet ein USB-Gerät mit Vendor-ID `0x146A` und Product-ID `0x0004` bzw. `0x0001`. `KnoblochProtocol` bietet `exchange(outputs=0)` und `stop_all()`. `KnoblochUniversalInterface` enthält `start()`, `stop()`, `motor()`, `analog()`, `digital()`, `set_motor()`, `stop_all()`, `read_digital()`, `read_analog()` und `set_outputs()`.

Die Legacy-Implementierung verwendet ein anderes Protokoll und hat andere Laufzeitsemantik als DFTP. Beispiele und Verdrahtung nicht ungeprüft zwischen beiden Varianten übertragen.

## Modelle und Beispiele

Im Archiv liegen die Modelle `TrafficLight`, `ToolMachine`, `AerialRotor` und `TowerOfHanoi` unter `fischertechnik.models`. Sie bekommen jeweils ein `DftpUniversalInterface` injiziert. Die Programme in `models/*/main.py` zeigen den Start über Serial-Transport, Protokoll und Interface. Im `scripts/`-Verzeichnis befinden sich unter anderem DFTP-Demos für PING/Motoren, PWM/Analogmessung, Sequenzen und EX/EY-Kalibrierung.

`TowerOfHanoi` besitzt derzeit unter anderem `initialize()`, `teach_in()`, Bewegungsmethoden, `save_position()` und `run()`. Das ist eine **Modellanwendung in Entwicklung**, keine abgeschlossene allgemeine Positionierungs-API.

## Fehlerbehandlung und Einschränkungen

- Die Serial-Verbindung hat derzeit einen Lese- und Schreibtimeout von jeweils einer Sekunde; `_read_exact()` sammelt unvollständige Antworten bis zur erwarteten Länge.
- Im Protokoll werden Request-ID, Kommando, Status und CRC geprüft. Ein fehlgeschlagener Schreibvorgang kann Host- und Hardwarezustand auseinanderlaufen lassen.
- Der Heartbeat-Thread merkt sich Verbindungsfehler. Lifecycle-Aufrufe (`start`/`stop`) sind derzeit nicht ausdrücklich gegen gleichzeitige Aufrufe abgesichert.
- `DftpUniversalInterface` enthält im geprüften Stand **eine doppelte Definition von `_check_running()`** (eine davon verschachtelt in `stop()`). Das sollte im Quellcode bereinigt werden; wir dokumentieren die tatsächlich wirksame Klassenmethode.
- In `TemperatureSensor` ist die Widerstandsumrechnung nur eine vorläufige Näherung.
- Vor unbeaufsichtigter Mechaniknutzung sind Not-Halt, Endanschläge, Watchdog-Verhalten und Fehlerfälle praktisch zu testen.

## Dokumentationsabgleich

Diese Fassung ersetzt die ältere Aussage, Analog-/Sensorabstraktion und Sequencer-Anbindung seien vollständig offen: entsprechende APIs sind bereits implementiert. Noch zu verifizieren sind Installation/Testkonfiguration im **vollständigen** Repository sowie die tatsächliche Hardwarefunktion jeder beschriebenen Methode.
