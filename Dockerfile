FROM python:3.12-slim

WORKDIR /app
COPY circuit_calculator.py .
COPY circuits/ ./circuits/
ENTRYPOINT ["python", "/app/circuit_calculator.py"]
