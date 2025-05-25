#!/usr/bin/env python3
import argparse
import csv
import logging
import sys
import time

from cl24 import CL24Reader


def dump_data(reader, outfile):
    fieldnames = "ts mode setpoint on voltage current power energy capacity".split()
    writer = csv.DictWriter(outfile, fieldnames=fieldnames)
    writer.writeheader()
    try:
        while True:
            reader.query_measurement_report()
            reader.query_settings_report()
            data = {
                "ts": time.time(),
                "mode": reader.mode,
                "setpoint": reader.setpoint,
                "on": reader.load_on,
                "voltage": reader.voltage,
                "current": reader.current,
                "power": reader.power,
                "energy": reader.energy,
                "capacity": reader.capacity,
            }
            writer.writerow(data)
            if outfile is not sys.stdout:
                outfile.flush()
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("Dumping stopped by user.")

def main():
    parser = argparse.ArgumentParser(description="Atorch CL24 Command Line Tool - set device parameters.")
    parser.add_argument(
        "--log-level",
        type=str,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="WARNING",
        help="Set logging level",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Set logging level to INFO")
    parser.add_argument("-s", "--setpoint", type=float, help="Float value for setpoint parameter")
    parser.add_argument(
        "-m",
        "--mode",
        type=str,
        help="Operating mode, one of [CC, CV, CR, CP, BRT, PT, CT, CDC, CDCDC, CDxn]",
    )
    parser.add_argument("--active-brightness", type=int, help="Active brightness value (0-9)")
    parser.add_argument("--standby-brightness", type=int, help="Standby brightness value (0-9)")
    parser.add_argument("--standby-timeout", type=int, help="Standby timeout value")

    group = parser.add_mutually_exclusive_group()
    group.add_argument("-1", "--on", action="store_true", help="Switch load ON")
    group.add_argument("-0", "--off", action="store_true", help="Switch load OFF")
    
    parser.add_argument("--dump", "-d", action="store_true", help="Dump measurements in CSV format")
    parser.add_argument("--outfile", "-o", type=str, help="CSV output file (defaults to stdout if not specified)")

    args = parser.parse_args()
    if len(sys.argv) == 1:  # No command-line actions provided
        parser.print_help()
        sys.exit(1)

    log_level = "INFO" if args.verbose else args.log_level
    logging.basicConfig(level=getattr(logging, log_level))

    reader = CL24Reader()



    if args.active_brightness is not None:
        logging.info("Setting active brightness to %d", args.active_brightness)
        reader.set_active_brightness(args.active_brightness)

    if args.standby_brightness is not None:
        logging.info("Setting standby brightness to %d", args.standby_brightness)
        reader.set_standby_brightness(args.standby_brightness)

    if args.standby_timeout is not None:
        logging.info("Setting standby timeout to %d", args.standby_timeout)
        reader.set_standby_timeout(args.standby_timeout)

    if args.mode is not None:
        logging.info("Setting mode to %s", args.mode)
        reader.mode = args.mode

    if args.setpoint is not None:
        logging.info("Setting setpoint to %0.3f", args.setpoint)
        reader.setpoint = args.setpoint

    if args.on:
        logging.info("Setting load_on to True")
        reader.load_on = True
    elif args.off:
        logging.info("Setting load_on to False")
        reader.load_on = False


    if args.dump:
        if args.outfile:
            with open(args.outfile, 'w', newline='') as of:
                dump_data(reader, of)
        else:
            dump_data(reader, sys.stdout)
        return

if __name__ == "__main__":
    main()
