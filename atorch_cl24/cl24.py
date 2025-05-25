#!/usr/bin/env python3
"""
Script to read measurements from Atorch CL24 using the python-hid binding.
Sends two request types (0x05 and 0x03) and parses responses.
  - Integer report (0x05) → voltage, current, power, resistance, energy, capacity, temperature, MOS temp, fan RPM, load status
  - Float report   (0x03) → same metrics as IEEE‑754 floats at matching offsets
Requires: pip install hid
"""
import logging
import struct
import time

import hid  # python-hid binding providing hid.device()


class CL24Reader:
    BASE_WRITE = [0x55, 0x05, 0x01, 0x05, 0x0b, 0x00, 0x8c, 0xee,
                  0xff, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
    
    MODES = ["CC", "CV", "CR", "CP", "BRT", "PT", "CT", "CDC", "CDCDC", "CDxn"]

    def __init__(self, vendor_id=0x0483, product_id=0x5750):
        self.vendor_id = vendor_id
        self.product_id = product_id
        self.dev = self.open_device()
        self.measurements = {}
        self.settings = {}

    def open_device(self):
        try:
            dev = hid.device()
            dev.open(self.vendor_id, self.product_id)
            dev.set_nonblocking(False)
            return dev
        except IOError:
            logging.error("Failed to open HID device")
            raise
    def _parse_measurement_report(self, report):
        data = bytes(report)
        def u(off, fmt, divisor=1000.0):
            val, = struct.unpack_from(fmt, data, off)
            return val / divisor
        self.measurements = {
            "voltage": u(8, "<H"),
            "current": u(12, "<I"),
            "power": u(16, "<I"),
            "resistance": u(20, "<I"),
            "energy": u(24, "<I"),
            "capacity": u(28, "<I"),
            "cpu_temp": u(32, "<I"),
            "mos_temp": u(40, "<I"),
            "fan_rpm": u(44, "<I"),
            "load_on": bool(u(52, "<I", 1))
        }

    def _parse_settings_report(self, report):
        data = bytes(report)
        def f32(off):
            f, = struct.unpack_from(">f", data, off)
            return f
        mode = report[48]
        self.settings = {
            "setpoint": f32(4),
            "full_v": f32(24),
            "cut_off_vol": f32(20),
            "mode": self.MODES[mode] if mode < len(self.MODES) else mode,            
        }

    def query_measurement_report(self):
        buf = self.BASE_WRITE[:]
        buf[3] = 0x05
        self.dev.write(buf)
        rpt = self.dev.read(64)
        if rpt:
            logging.debug("got measurements report: %s", " ".join(f"{x:02x}" for x in rpt))
            self._parse_measurement_report(rpt)
            logging.info(
                "V=%0.3fV I=%0.3fA P=%0.3fW R=%0.3fΩ "
                "E=%0.3fWh C=%0.3f mAh TCPU=%0.3f°C TFET=%0.3f°C "
                "F=%0.0fRPM ON=%s",
                self.measurements["voltage"],
                self.measurements["current"],
                self.measurements["power"],
                self.measurements["resistance"],
                self.measurements["energy"],
                self.measurements["capacity"],
                self.measurements["cpu_temp"],
                self.measurements["mos_temp"],
                self.measurements["fan_rpm"],
                1 if self.measurements["load_on"] else 0
            )

    def query_settings_report(self):
        buf = self.BASE_WRITE[:]
        buf[3] = 0x03
        self.dev.write(buf)
        rpt = self.dev.read(64)
        if rpt:
            logging.debug("got settings report: %s", " ".join(f"{x:02x}" for x in rpt))
            self._parse_settings_report(rpt)
            logging.info("SETTINGS: setpoint=%0.4f(A,V,W,...) FULLV=%0.3fV VCUT=%0.3fV MODE=%s",
                         self.settings["setpoint"],
                         self.settings["full_v"],
                         self.settings["cut_off_vol"],
                         self.settings["mode"] )

    def _send_cmd(self, cmd, arg):
        buf = self.BASE_WRITE[:]
        buf[3] = cmd
        buf[4:8] = arg
        logging.debug("sending data: %s", " ".join(f"{x:02x}" for x in buf))
        time.sleep(0.05)
        self.dev.write(buf)
        time.sleep(0.1)

    def _set_float_parameter(self, param, value):
        self._send_cmd(param, struct.pack(">f", value))

    def _set_int_parameter(self, param, value):
        self._send_cmd(param, struct.pack(">I", value))

    def _set_bool_parameter(self, param, value):
        self._send_cmd(param, struct.pack("<I", 1 if value else 0))

    def _set_mode(self, mode_str):
        if mode_str not in self.MODES:
            raise ValueError(f"Invalid mode: {mode_str}")
        mode_id = self.MODES.index(mode_str)
        self._send_cmd(0x47+mode_id, [0x00, 0x00, 0x00, 0x00])

    def open_settings_menu(self):
        self._send_cmd(0x46, [0x00, 0x00, 0x00, 0x00])

    @property
    def setpoint(self):
        return round(self.settings.get("setpoint", None), 4)

    @setpoint.setter
    def setpoint(self, value):
        self.query_settings_report()
        if value == self.setpoint:
            logging.debug("setpoint is already set to %s", value)
            return
        self._set_float_parameter(0x21, value)

    @property
    def mode(self):
        return self.settings.get("mode", None)
    @mode.setter
    def mode(self, value):
        self.query_settings_report()
        if value == self.mode:
            logging.debug("Mode is already set to %s", value)
            return

        self.open_settings_menu()
        self._set_mode(value)

    def set_active_brightness(self, value):
        if value < 0 or value > 9:
            raise ValueError("Brightness must be between 0 and 9")
        self._set_int_parameter(0x22, value)

    def set_standby_brightness(self, value):
        if value < 0 or value > 9:
            raise ValueError("Brightness must be between 0 and 9")
        self._set_int_parameter(0x23, value)

    def set_standby_timeout(self, value):
        self._set_int_parameter(0x24, value)

    @property
    def load_on(self):
        return self.measurements.get("load_on", None)
    @load_on.setter
    def load_on(self, value):
        self.query_measurement_report()
        if value == self.load_on:
            logging.debug("Load_on is already set to %s", value)
            return
        self._set_bool_parameter(0x25, value)

    @property
    def voltage(self):
        return self.measurements.get("voltage", None)

    @property
    def current(self):
        return self.measurements.get("current", None)

    @property
    def power(self):
        return self.measurements.get("power", None)

    @property
    def resistance(self):
        return self.measurements.get("resistance", None)

    @property
    def energy(self):
        return self.measurements.get("energy", None)

    @property
    def capacity(self):
        return self.measurements.get("capacity", None)

    @property
    def cpu_temp(self):
        return self.measurements.get("cpu_temp", None)

    @property
    def mos_temp(self):
        return self.measurements.get("mos_temp", None)

    @property
    def fan_rpm(self):
        return self.measurements.get("fan_rpm", None)
    
def main():
    logging.getLogger().setLevel(logging.DEBUG)
    reader = CL24Reader()
    reader.query_settings_report()
    reader.query_measurement_report()
    
if __name__ == "__main__":
    main()
