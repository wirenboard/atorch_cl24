# Atorch-cl24

Atorch-cl24 is a command-line tool and Python package for interacting with the CL24 Atorch Electronic Load.
It communicates exclusively via a USB HID interface. Note that this tool does not work when the device is connected via BLE or WiFi,
nor is it compatible with older Atorch Electronic Loads that use a USB Serial interface.

## Features

- Query measurement and settings reports from the device.
- Set device parameters like setpoint, mode, brightness, and more.
- Dump live measurement data to CSV.

## Protocol Description

The communication protocol for the CL24 Atorch Electronic Load was reverse-engineered by capturing USB HID dumps with Wireshark while using the vendor’s tool. This enabled us to identify the commands and their response formats.

Communication is performed by sending and receiving 64-byte packets via the HID interface.

Example:
- Request Packet (to query measurement report):
  ```
  PREAMBLE: 55 05 01
  TYPE: 05
  UNKNOWN: 0b 00 8c ee ff 00 00 00 00 00 00 00 00 ... [total 64 bytes]
  ```

- Response Packet (Measurement Report):
  ```
  PREAMBLE: aa 05 01
  TYPE: 05
  DATA (32-bit blocks): 00 00 00 00   b9 2f 00 00
                        00 00 00 00   00 00 00 00
                        77 96 98 00   1e 00 00 00
                        44 0c 00 00   30 75 00 00
                        45 1f 04 00   2d 5c 00 00
                        10 af 13 00   00 00 00 00
                        00 00 00 00   20 00 ee ff
  ```
- Command Packet (To change mode, setpoint, etc):
  ```
  PREAMBLE: 55 05 01
  CMD: 47
  ARGUMENT (32-bit): 00 00 00 00
  UKNOWN: ee ff 00 00 00 00 ... [total 64 bytes]
  ```


The protocol defines the following request types:

- Measurement Report (command 0x05): Returns integer-based values for voltage, current, power, resistance, energy, capacity, temperature, MOS temperature, fan RPM, and load status.
- Settings Report (command 0x03): Returns IEEE‑754 floating-point values for parameters such as setpoint, full voltage, cut-off voltage, and operating mode.
- Update Settings Commands:
  - Update Setpoint (command 0x21)
  - Update Active Brightness (command 0x22)
  - Update Standby Brightness (command 0x23)
  - Update Standby Timeout (command 0x24)
  - Update Load On/Off (command 0x25)
  - Open Settings Menu (command 0x46) followed by updating Mode (command 0x47 + mode index)

This reverse-engineered protocol is implemented in the tool to query measurements and configure device parameters.

## Installation

1. Clone the repository:
   ```
   git clone <repository-url>
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## Usage

### Command-Line Interface

Use the provided command-line tool to interact with the device. For example:

- Set device parameters:
  ```
  ./atorch_cl24/cli.py --setpoint 3.14 --mode CC
  ```
- Dump measurements:
  ```
  ./atorch_cl24/cli.py --dump --outfile measurements.csv
  ```

You can also combine actions in a single command. For instance, the command below sets the mode to CP, setpoint to 5, turns the load ON, and starts dumping data:
```
sudo python atorch_cl24/cli.py --mode CP --setpoint 5 -1 --dump
```
The expected output is:
```
ts,mode,setpoint,on,voltage,current,power,energy,capacity
1745952307.4913723,CP,5.0,True,11.944,0.0,0.0,15.794,1398.341
1745952308.4952931,CP,5.0,True,11.864,0.22,2.628,15.794,1398.341
1745952309.499386,CP,5.0,True,11.825,0.31,3.679,15.795,1398.407
1745952310.5034919,CP,5.0,True,11.81,0.364,4.314,15.796,1398.498
1745952311.5071852,CP,5.0,True,11.798,0.39,4.615,15.798,1398.6
```

If no command-line actions are provided, the tool will display this help message.

## File Structure

- `/atorch_cl24/cl24.py` - Contains the `CL24Reader` class for communicating with the device.
- `/atorch_cl24/cli.py` - Implements the CLI for interacting with Atorch devices.
- `README.md` - This file.

## License

MIT
