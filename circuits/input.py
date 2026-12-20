"""Read and validate circuit descriptions from JSON."""

import json
import math
from pathlib import Path
from typing import TypedDict

from .models import CIRCUIT_TYPES, Circuit, CircuitError, Resistor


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
