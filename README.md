# 8-Bit von Neumann CPU in Excel & Python (Assignment 2)

Gate-level simulation of an 8-bit von Neumann architecture built from scratch in Python 3.13, paired with an automated Excel workbook generator (`output/von_neumann_cpu.xlsx`) that implements live logic gates, ripple-carry adders, a selectable 8-bit ALU, registers, and RAM using native Excel cell formulas.

## Architecture

- `src/logic_framework/` - primitive logic gates (NOT, AND, OR, XOR), half/full adders, 8-bit registers, and a gate-level 8-bit ALU (`ADD`, `SUB`, `MUL`, `DIV`, `AND`, `OR`, `XOR`, `NOT`).
- `src/validators/` - strict validation for unsigned 8-bit bytes (`0..255`), RAM addresses, register names (`AX..DX`), and opcodes.
- `src/services/` - full CPU model (`RAM`, `BusInterfaceUnit`, `ExecutionUnit`, `VonNeumannCPU`) running fetch-decode-execute cycles.
- `src/excel_exporter/` - `openpyxl` builder that exports `output/von_neumann_cpu.xlsx` with live Excel formulas.
- `tests/` - unit and integration test suite with **100% statement coverage** across all `src/` modules.
- `docs/api/` - auto-generated HTML API documentation (`pdoc`).
- `docs/EXCEL_GUIDE.md` - cell-by-cell reference for every sheet and formula in the generated workbook.

## Installation & Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Generating the Excel Workbook

```bash
python -c "from src.excel_exporter.workbook_builder import export_cpu_workbook; print(export_cpu_workbook('output/von_neumann_cpu.xlsx'))"
```

Open `output/von_neumann_cpu.xlsx` in Microsoft Excel or Apple Numbers and edit operand bits or cell `B14` on `ALU_8Bit` to watch live recalculation.

## Running Tests & Coverage

```bash
pytest --cov=src --cov-report=term-missing
```

## Regenerating API Documentation

```bash
PYTHONPATH=. pdoc src -o docs/api
```
