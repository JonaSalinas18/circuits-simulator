"""Unit tests for circuit_calculator.py. Run with: python3 -m pytest"""

import codecs
import csv
import json
import math
import sys

import pytest

import circuit_calculator as cc


def make_circuit(circuit_type, voltage, *resistances):
    """Build a Circuit with resistors named R1, R2, ..."""
    resistors = tuple(
        cc.Resistor(f"R{i}", ohms) for i, ohms in enumerate(resistances, start=1)
    )
    return cc.Circuit(circuit_type, voltage, resistors)


def make_data(**changes):
    """Valid input dictionary; keyword arguments override single fields."""
    data = {
        "type": "series",
        "voltage_volts": 12,
        "resistors": [
            {"id": "R1", "resistance_ohms": 4},
            {"id": "R2", "resistance_ohms": 8},
        ],
    }
    data.update(changes)
    return data


# --------------------------------------------------------------------------
# Calculation
# --------------------------------------------------------------------------


def test_series_circuit():
    circuit = make_circuit(cc.SERIES, 12, 4, 8)

    assert cc.equivalent_resistance(circuit) == pytest.approx(12)

    r1, r2 = cc.calculate(circuit)
    # The same 1 A flows through both resistors; the voltage divides 4 V / 8 V.
    assert (r1.voltage_volts, r1.current_ma, r1.power_watts) == pytest.approx(
        (4, 1000, 4)
    )
    assert (r2.voltage_volts, r2.current_ma, r2.power_watts) == pytest.approx(
        (8, 1000, 8)
    )


def test_parallel_circuit():
    circuit = make_circuit(cc.PARALLEL, 20, 10, 40)

    assert cc.equivalent_resistance(circuit) == pytest.approx(8)

    r1, r2 = cc.calculate(circuit)
    # Both resistors see the full 20 V; the current divides 2 A / 0.5 A.
    assert (r1.voltage_volts, r1.current_ma, r1.power_watts) == pytest.approx(
        (20, 2000, 40)
    )
    assert (r2.voltage_volts, r2.current_ma, r2.power_watts) == pytest.approx(
        (20, 500, 10)
    )


def test_single_resistor_is_the_same_in_series_and_parallel():
    series = cc.calculate(make_circuit(cc.SERIES, 9, 3))
    parallel = cc.calculate(make_circuit(cc.PARALLEL, 9, 3))

    assert series == parallel


@pytest.mark.parametrize("circuit_type", cc.CIRCUIT_TYPES)
def test_negative_voltage_gives_negative_current_and_positive_power(circuit_type):
    results = cc.calculate(make_circuit(circuit_type, -6, 2, 4))

    for result in results:
        assert result.voltage_volts < 0
        assert result.current_ma < 0
        assert result.power_watts > 0


def test_results_keep_input_order():
    results = cc.calculate(make_circuit(cc.PARALLEL, 5, 30, 10, 20))

    assert [r.resistor_id for r in results] == ["R1", "R2", "R3"]


def test_equivalent_resistance_out_of_range():
    with pytest.raises(cc.CircuitError, match="supported range"):
        cc.equivalent_resistance(make_circuit(cc.SERIES, 1, 1e308, 1e308))


# --------------------------------------------------------------------------
# Input validation
# --------------------------------------------------------------------------


def test_parse_valid_circuit():
    circuit = cc.parse_circuit(make_data())

    assert circuit == make_circuit(cc.SERIES, 12.0, 4.0, 8.0)


def test_resistor_ids_are_stripped():
    data = make_data(resistors=[{"id": "  R1 ", "resistance_ohms": 1}])

    assert cc.parse_circuit(data).resistors[0].resistor_id == "R1"


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ([], "must be a JSON object"),
        (make_data(type="mixed"), "type must be one of"),
        (make_data(voltage_volts=None), "voltage_volts must be a number"),
        (make_data(voltage_volts=True), "voltage_volts must be a number"),
        (make_data(voltage_volts="12"), "voltage_volts must be a number"),
        (make_data(voltage_volts=math.nan), "must be finite"),
        (make_data(voltage_volts=math.inf), "must be finite"),
        (make_data(resistors=[]), "non-empty array"),
        (make_data(resistors="R1"), "non-empty array"),
        (make_data(resistors=[5]), r"resistors\[0\] must be an object"),
        (
            make_data(resistors=[{"id": "", "resistance_ohms": 1}]),
            "id must be a non-empty string",
        ),
        (
            make_data(resistors=[{"id": "   ", "resistance_ohms": 1}]),
            "id must be a non-empty string",
        ),
        (
            make_data(resistors=[{"id": "R1"}]),
            "resistance_ohms must be a number",
        ),
        (
            make_data(resistors=[{"id": "R1", "resistance_ohms": 0}]),
            "greater than zero",
        ),
        (
            make_data(resistors=[{"id": "R1", "resistance_ohms": -3}]),
            "greater than zero",
        ),
        (
            make_data(resistors=[{"id": "R1", "resistance_ohms": 10**400}]),
            "too large",
        ),
        (
            make_data(
                resistors=[
                    {"id": "R1", "resistance_ohms": 1},
                    {"id": " R1", "resistance_ohms": 2},
                ]
            ),
            "Duplicate resistor id 'R1'",
        ),
    ],
)
def test_invalid_input_is_rejected(data, message):
    with pytest.raises(cc.CircuitError, match=message):
        cc.parse_circuit(data)


# --------------------------------------------------------------------------
# Files and output formatting
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (100.0, "100"),
        (0.0, "0"),
        (0.5, "0.5"),
        (263.63636, "263.636"),
        (0.1234, "0.123"),
        (-0.0, "0"),
        (-0.0004, "0"),  # must not be written as "-0"
        (-0.04, "-0.04"),
    ],
)
def test_format_number(value, expected):
    assert cc.format_number(value) == expected


def test_load_circuit_accepts_utf8_bom(tmp_path):
    path = tmp_path / "circuit.json"
    path.write_bytes(codecs.BOM_UTF8 + json.dumps(make_data()).encode("utf-8"))

    assert cc.load_circuit(path) == make_circuit(cc.SERIES, 12.0, 4.0, 8.0)


def test_load_circuit_reports_invalid_json_with_file_name(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(cc.CircuitError, match="broken.json"):
        cc.load_circuit(path)


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as results_file:
        return list(csv.reader(results_file))


def run_main(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["circuit_calculator.py", *map(str, args)])
    cc.main()


def test_main_writes_csv(tmp_path, monkeypatch):
    input_path = tmp_path / "circuit.json"
    output_path = tmp_path / "results.csv"
    input_path.write_text(json.dumps(make_data()), encoding="utf-8")

    run_main(monkeypatch, input_path, output_path)

    assert read_csv(output_path) == [
        ["ID", "Resistance_ohms", "Voltage_volts", "Current_mA", "Power_watts"],
        ["R1", "4", "4", "1000", "4"],
        ["R2", "8", "8", "1000", "8"],
    ]


def test_main_refuses_to_overwrite_the_input(tmp_path, monkeypatch, capsys):
    input_path = tmp_path / "circuit.json"
    original = json.dumps(make_data())
    input_path.write_text(original, encoding="utf-8")

    with pytest.raises(SystemExit) as exit_info:
        run_main(monkeypatch, input_path, input_path)

    assert exit_info.value.code == 1
    assert "must be different files" in capsys.readouterr().err
    assert input_path.read_text(encoding="utf-8") == original


def test_main_reports_missing_input_file(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit) as exit_info:
        run_main(monkeypatch, tmp_path / "missing.json", tmp_path / "results.csv")

    assert exit_info.value.code == 1
    assert capsys.readouterr().err.startswith("error:")
    assert not (tmp_path / "results.csv").exists()
