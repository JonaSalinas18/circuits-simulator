# Basic DC circuit calculator

Calculate resistance, voltage, current, and power for an ideal DC voltage source
connected to resistors in either series or parallel. The calculator uses the Python standard library and runs on Python 3.10 or newer.

## Run locally

```sh
python3 circuit_calculator.py series_example.json series_results.csv
python3 circuit_calculator.py parallel_example.json parallel_results.csv
```

## Run with Docker

Build the image from the repository root, then mount that directory so the
container can read the input and write the CSV back to your machine.

```sh
docker build -t circuits-simulator .
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/data" circuits-simulator /data/series_example.json /data/series_results.csv
```

## Input

The repository includes a [series example](series_example.json) and a
[parallel example](parallel_example.json).

| Field | Value |
| --- | --- |
| `type` | `series` or `parallel` for the whole circuit |
| `voltage_volts` | Finite source voltage |
| `resistors` | Non-empty array of resistor objects |

Each resistor has a unique, non-empty string `id` (leading and trailing
whitespace is ignored) and a finite
`resistance_ohms` greater than zero. To connect the same resistors in parallel,
change `type` from `series` to `parallel`.

## Output

The CSV reports resistance, voltage, current in milliamperes (mA), and dissipated
power for each resistor in input order, rounded to at most three decimal places.
With a negative source voltage, resistor voltages and
currents are negative, and dissipated power is positive.

The series example describes a 12 V circuit with
a 4 Ω and an 8 Ω resistor.

| ID | Resistance (Ω) | Voltage (V) | Current (mA) | Power (W) |
| --- | ---: | ---: | ---: | ---: |
| R1 | 4 | 4 | 1000 | 4 |
| R2 | 8 | 8 | 1000 | 8 |

## Project structure

| File | Purpose |
| --- | --- |
| `circuit_calculator.py` | Command-line entry point |
| `circuits/models.py` | Circuit and resistor data models, constants and errors |
| `circuits/input.py` | JSON loading and input validation |
| `circuits/calculation.py` | Equivalent resistance, voltage, current and power calculations |
| `circuits/output.py` | CSV writing and number formatting |
| `tests/test_circuit_calculator.py` | Tests for the calculator |

## Tests

Run with

```sh
pip install pytest
python3 -m pytest
```
