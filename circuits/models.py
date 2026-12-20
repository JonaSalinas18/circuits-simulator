"""Shared circuit models, circuit types and errors."""

from dataclasses import dataclass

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
