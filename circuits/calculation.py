"""Calculate the electrical quantities of series and parallel circuits."""

import math

from .models import SERIES, Circuit, CircuitError, ResistorResult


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
