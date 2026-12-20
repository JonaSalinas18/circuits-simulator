"""Format and write resistor results to CSV."""

import csv
from pathlib import Path

from .models import ResistorResult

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
