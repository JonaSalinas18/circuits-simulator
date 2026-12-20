"""Calculate ideal DC resistive circuits connected in series or parallel."""

import argparse
from pathlib import Path

from circuits.calculation import calculate, equivalent_resistance
from circuits.input import (
    CircuitInput,
    ResistorInput,
    load_circuit,
    parse_circuit,
    parse_resistor,
    read_number,
)
from circuits.models import (
    CIRCUIT_TYPES,
    PARALLEL,
    SERIES,
    Circuit,
    CircuitError,
    Resistor,
    ResistorResult,
)
from circuits.output import CSV_HEADER, format_number, write_results

__all__ = [
    "CIRCUIT_TYPES",
    "PARALLEL",
    "SERIES",
    "CSV_HEADER",
    "Circuit",
    "CircuitError",
    "CircuitInput",
    "Resistor",
    "ResistorInput",
    "ResistorResult",
    "calculate",
    "equivalent_resistance",
    "format_number",
    "load_circuit",
    "main",
    "parse_circuit",
    "parse_resistor",
    "read_number",
    "write_results",
]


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
