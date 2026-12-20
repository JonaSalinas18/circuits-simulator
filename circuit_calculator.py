"""Calculate ideal DC resistive circuits connected in series or parallel."""

import argparse
import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

SERIES = "series"
PARALLEL = "parallel"
CIRCUIT_TYPES = (SERIES, PARALLEL)


class CircuitError(ValueError):
    """The input is invalid or the circuit cannot be calculated."""


@dataclass(frozen=True)
class Resistor:
    resistor_id: str
    resistance_ohms: float


@dataclass(frozen=True)
class Circuit:
    circuit_type: str
    voltage_volts: float
    resistors: tuple[Resistor, ...]


@dataclass(frozen=True)
class ResistorResult:
    resistor_id: str
    resistance_ohms: float
    voltage_volts: float
    current_ma: float
    power_watts: float


# --------------------------------------------------------------------------
# Input: reading and validating the circuit description
# --------------------------------------------------------------------------


class ResistorInput(TypedDict):
    id: str
    resistance_ohms: int | float


class CircuitInput(TypedDict):
    type: str
    voltage_volts: int | float
    resistors: list[ResistorInput]


def read_number(value: int | float, field: str) -> float:
    """Return value as a finite float; booleans and non-numbers are rejected."""
    if type(value) not in (int, float):
        raise CircuitError(f"{field} must be a number, got {value!r}.")

    try:
        number = float(value)
    except OverflowError:
        raise CircuitError(f"{field} is too large to be represented.") from None

    if not math.isfinite(number):
        raise CircuitError(f"{field} must be finite, got {value!r}.")

    return number


def parse_resistor(item: ResistorInput, index: int) -> Resistor:
    """Validate one entry of the "resistors" array."""
    field = f"resistors[{index}]"
    if not isinstance(item, dict):
        raise CircuitError(f"{field} must be an object.")

    resistor_id = item.get("id")
    if not isinstance(resistor_id, str) or not resistor_id.strip():
        raise CircuitError(f"{field}.id must be a non-empty string.")

    resistance_field = f"{field}.resistance_ohms"
    resistance = read_number(item.get("resistance_ohms"), resistance_field)
    if resistance <= 0:
        raise CircuitError(
            f"{resistance_field} must be greater than zero, got {resistance!r}."
        )

    return Resistor(resistor_id.strip(), resistance)


def parse_circuit(data: CircuitInput) -> Circuit:
    """Validate the decoded JSON document and build a Circuit from it."""
    if not isinstance(data, dict):
        raise CircuitError("Input must be a JSON object.")

    circuit_type = data.get("type")
    if circuit_type not in CIRCUIT_TYPES:
        raise CircuitError(
            f"type must be one of {', '.join(CIRCUIT_TYPES)}, got {circuit_type!r}."
        )

    voltage = read_number(data.get("voltage_volts"), "voltage_volts")

    items = data.get("resistors")
    if not isinstance(items, list) or not items:
        raise CircuitError("resistors must be a non-empty array.")

    resistors = []
    seen_ids = set()
    for index, item in enumerate(items):
        resistor = parse_resistor(item, index)
        if resistor.resistor_id in seen_ids:
            raise CircuitError(
                f"Duplicate resistor id {resistor.resistor_id!r} in resistors[{index}]."
            )
        seen_ids.add(resistor.resistor_id)
        resistors.append(resistor)

    return Circuit(circuit_type, voltage, tuple(resistors))


def load_circuit(path: Path) -> Circuit:
    """Read a circuit description from a JSON file."""
    try:
        # utf-8-sig also accepts files saved with a byte order mark.
        with path.open(encoding="utf-8-sig") as circuit_file:
            data = json.load(circuit_file)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise CircuitError(f"{path}: invalid JSON file ({error}).") from error
    except RecursionError:
        raise CircuitError(f"{path}: JSON is nested too deeply.") from None

    return parse_circuit(data)


# --------------------------------------------------------------------------
# Calculation
# --------------------------------------------------------------------------


def equivalent_resistance(circuit: Circuit) -> float:
    """Return the resistance of the whole circuit as seen by the source."""
    resistances = [resistor.resistance_ohms for resistor in circuit.resistors]

    try:
        if circuit.circuit_type == SERIES:
            total = math.fsum(resistances)
        else:
            # Same as 1 / sum(1 / r), but scaled by the smallest resistance so
            # that extreme values neither overflow nor underflow in 1 / r.
            smallest = min(resistances)
            total = smallest / math.fsum(smallest / r for r in resistances)
    except OverflowError:
        total = math.inf

    if not 0 < total < math.inf:
        raise CircuitError("Equivalent resistance is outside the supported range.")

    return total


def calculate(circuit: Circuit) -> list[ResistorResult]:
    """Return voltage, current and power for each resistor, in input order."""
    total_current = circuit.voltage_volts / equivalent_resistance(circuit)
    if not math.isfinite(total_current):
        raise CircuitError("Total current is outside the supported range.")

    results = []
    for resistor in circuit.resistors:
        if circuit.circuit_type == SERIES:
            current_a = total_current
            voltage_v = current_a * resistor.resistance_ohms
        else:
            voltage_v = circuit.voltage_volts
            current_a = voltage_v / resistor.resistance_ohms

        power_w = voltage_v * current_a
        current_ma = current_a * 1000

        if not all(map(math.isfinite, (voltage_v, current_ma, power_w))):
            raise CircuitError(
                f"Result for {resistor.resistor_id!r} is outside the supported range."
            )

        results.append(
            ResistorResult(
                resistor_id=resistor.resistor_id,
                resistance_ohms=resistor.resistance_ohms,
                voltage_volts=voltage_v,
                current_ma=current_ma,
                power_watts=power_w,
            )
        )

    return results


# --------------------------------------------------------------------------
# Output: CSV
# --------------------------------------------------------------------------

CSV_HEADER = ("ID", "Resistance_ohms", "Voltage_volts", "Current_mA", "Power_watts")


def format_number(value: float) -> str:
    """Round to three decimals, drop trailing zeros and never print "-0"."""
    # Adding 0.0 turns a negative zero (e.g. from rounding -0.0004) into 0.0.
    rounded = round(value, 3) + 0.0
    return f"{rounded:.3f}".rstrip("0").rstrip(".")


def write_results(path: Path, results: list[ResistorResult]) -> None:
    """Write one CSV row per resistor. Keep the header and the rows in sync."""
    with path.open("w", encoding="utf-8", newline="") as results_file:
        writer = csv.writer(results_file)
        writer.writerow(CSV_HEADER)

        for result in results:
            writer.writerow(
                (
                    result.resistor_id,
                    format_number(result.resistance_ohms),
                    format_number(result.voltage_volts),
                    format_number(result.current_ma),
                    format_number(result.power_watts),
                )
            )


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input circuit JSON file")
    parser.add_argument("output", type=Path, help="Output results CSV file")
    args = parser.parse_args()

    try:
        # samefile() follows symlinks and hard links, so no resolve() is needed.
        if args.output.exists() and args.input.samefile(args.output):
            raise CircuitError("Input and output must be different files.")

        circuit = load_circuit(args.input)
        results = calculate(circuit)
        write_results(args.output, results)
    except (CircuitError, OSError) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
