"""Calculate ideal DC resistive circuits connected in series or parallel."""

import argparse
import csv
import json
import math
from pathlib import Path


def read_number(value, field, *, positive=False):
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a number")
    number = float(value)
    if not math.isfinite(number) or (positive and number <= 0):
        requirement = "finite and greater than zero" if positive else "finite"
        raise ValueError(f"{field} must be {requirement}")
    return number


def read_circuit(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")

    kind = data.get("type")
    if kind not in ("series", "parallel"):
        raise ValueError("type must be series or parallel")
    voltage = read_number(data.get("voltage_volts"), "voltage_volts")
    items = data.get("resistors")
    if not isinstance(items, list) or not items:
        raise ValueError("resistors must be a non-empty array")

    resistors = []
    names = set()
    for index, item in enumerate(items):
        field = f"resistors[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{field} must be an object")
        name = item.get("id")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{field}.id must be a non-empty string")
        if name in names:
            raise ValueError(f"duplicate resistor id {name!r}")
        resistance = read_number(
            item.get("resistance_ohms"), f"{field}.resistance_ohms", positive=True
        )
        names.add(name)
        resistors.append((name, resistance))
    return kind, voltage, resistors


def calculate(kind, source_voltage, resistors):
    if kind == "series":
        equivalent_resistance = math.fsum(resistance for _, resistance in resistors)
    else:
        smallest = min(resistance for _, resistance in resistors)
        equivalent_resistance = smallest / math.fsum(
            smallest / resistance for _, resistance in resistors
        )
    if equivalent_resistance <= 0:
        raise ValueError("equivalent resistance is outside the supported range")
    total_current = source_voltage / equivalent_resistance
    if not math.isfinite(total_current):
        raise ValueError("total current is outside the supported range")

    for name, resistance in resistors:
        if kind == "series":
            current = total_current
            voltage = current * resistance
        else:
            voltage = source_voltage
            current = voltage / resistance
        power = voltage * current
        current_milliamps = current * 1000
        if not all(map(math.isfinite, (voltage, current_milliamps, power))):
            raise ValueError(f"result for {name!r} is outside the supported range")
        yield name, resistance, voltage, current_milliamps, power


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="input circuit JSON file")
    parser.add_argument("output", type=Path, help="output results CSV file")
    args = parser.parse_args()

    try:
        if args.input.resolve() == args.output.resolve() or (
            args.output.exists() and args.input.samefile(args.output)
        ):
            raise ValueError("input and output must be different files")
        with args.input.open(encoding="utf-8") as source:
            data = json.load(source)
        rows = list(calculate(*read_circuit(data)))

        with args.output.open("w", encoding="utf-8", newline="") as destination:
            writer = csv.writer(destination)
            writer.writerow(
                ("id", "resistance_ohms", "voltage_volts", "current_milliamps", "power_watts")
            )
            for name, *values in rows:
                formatted = [f"{value:.3f}".rstrip("0").rstrip(".") for value in values]
                writer.writerow([name, *formatted])
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
