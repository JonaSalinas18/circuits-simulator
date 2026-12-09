"""
    Calculate ideal DC resistive circuits connected in series or parallel.
"""
import argparse
import csv
import json
import math
from pathlib import Path

def read_number(value, field):
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a number.")

    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{field} must be finite.")

    return number

def read_circuit(circuit_data):
    if not isinstance(circuit_data, dict):
        raise ValueError("Input must be a JSON object.")

    type_of_circuit = circuit_data.get("type")
    if type_of_circuit not in ("series", "parallel"):
        raise ValueError("Type of circuit must be series or parallel.")

    voltage = read_number(circuit_data.get("voltage_volts"), "voltage_volts")
    resistor_items = circuit_data.get("resistors")
    if not isinstance(resistor_items, list) or not resistor_items:
        raise ValueError("Resistors must be a non-empty array.")

    resistors_list = []
    resistor_ids_set = set()
    for index, resistor_item in enumerate(resistor_items):
        field = f"resistors[{index}]"
        if not isinstance(resistor_item, dict):
            raise ValueError(f"{field} must be an object.")

        resistor_id = resistor_item.get("id")
        if not isinstance(resistor_id, str) or not resistor_id.strip():
            raise ValueError(f"{field}.id must be a non-empty string.")

        if resistor_id in resistor_ids_set:
            raise ValueError(f"Duplicated resistor id {resistor_id!r}")

        resistance_field = f"{field}.resistance_ohms"
        resistance_value = read_number(resistor_item.get("resistance_ohms"), resistance_field)
        if resistance_value <= 0:
            raise ValueError(f"{resistance_field} must be greater than zero.")

        resistor_ids_set.add(resistor_id)
        resistors_list.append((resistor_id, resistance_value))

    return type_of_circuit, voltage, resistors_list

def calculate(type_of_circuit, source_voltage, resistors_list):
    if type_of_circuit == "series":
        equivalent_resistance = math.fsum(resistance for _, resistance in resistors_list)
    else:
        smallest = min(resistance for _, resistance in resistors_list)
        equivalent_resistance = smallest / math.fsum(smallest / resistance for _, resistance in resistors_list)

    if equivalent_resistance <= 0:
        raise ValueError("Equivalent resistance is outside the supported range.")

    total_current = source_voltage / equivalent_resistance
    if not math.isfinite(total_current):
        raise ValueError("Total current is outside the supported range.")

    for resistor_id, resistance_value in resistors_list:
        if type_of_circuit == "series":
            current_A = total_current
            voltage_v = current_A * resistance_value
        else:
            voltage_v = source_voltage
            current_A = voltage_v / resistance_value

        power_W = voltage_v * current_A
        current_mA = current_A * 1000

        if not all(map(math.isfinite, (voltage_v, current_mA, power_W))):
            raise ValueError(f"Result for {resistor_id!r} is outside the supported range.")

        yield resistor_id, resistance_value, voltage_v, current_mA, power_W

def write_results(output_path, resistors_result_rows):
    with output_path.open("w", encoding="utf-8", newline="") as results_file:
        writer = csv.writer(results_file)
        writer.writerow(("ID", "Resistance_ohms", "Voltage_volts", "Current_mA", "Power_watts"))

        for resistor_id, *values in resistors_result_rows:
            formatted = [f"{value:.3f}".rstrip("0").rstrip(".") for value in values]
            writer.writerow([resistor_id, *formatted])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input circuit JSON file")
    parser.add_argument("output", type=Path, help="Output results CSV file")
    args = parser.parse_args()
    input_path = args.input
    output_path = args.output

    try:
        if input_path.resolve() == output_path.resolve() or (output_path.exists() and input_path.samefile(output_path)):
            raise ValueError("Input and output must be different files.")

        with input_path.open(encoding="utf-8") as circuit_file:
            circuit_data = json.load(circuit_file)
        
        resistors_result_rows = list(calculate(*read_circuit(circuit_data)))

        write_results(output_path, resistors_result_rows)
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        parser.exit(1, f"error: {error}\n")

if __name__ == "__main__":
    main()
