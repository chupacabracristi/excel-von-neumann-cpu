# tests for the excel workbook generator and cell formulas

from pathlib import Path
from openpyxl import load_workbook
import pytest

from src.excel_exporter.workbook_builder import export_cpu_workbook
from src.services.cpu_machine import Instruction
from src.validators.cpu_validator import CPUValidationError


# check default export builds all 3 sheets with real formulas
def test_export_default_workbook(tmp_path: Path) -> None:
    out_file = tmp_path / "cpu_demo.xlsx"
    saved = export_cpu_workbook(str(out_file), init_a=42, init_b=15, opcode="ADD")
    assert saved.exists()

    wb = load_workbook(str(saved), data_only=False)
    assert wb.sheetnames == ["Gates_and_Adders", "ALU_8Bit", "CPU_RAM_Execution"]

    # make sure gate sheet actually has formulas not hardcoded numbers
    gates_ws = wb["Gates_and_Adders"]
    assert str(gates_ws["D2"].value).startswith("=")
    assert str(gates_ws["K9"].value).startswith("=")

    # check alu formulas and selected opcode
    alu_ws = wb["ALU_8Bit"]
    assert alu_ws["B14"].value == "ADD"
    assert str(alu_ws["J5"].value).startswith("=")
    assert str(alu_ws["B15"].value).startswith("=IF(")
    assert alu_ws["B16"].value == "=IF(J15=0,1,0)"

    # verify ram results from the default program (42+15=57 at ram 2, 42-15=27 at ram 3)
    cpu_ws = wb["CPU_RAM_Execution"]
    assert cpu_ws["B11"].value == 57
    assert cpu_ws["B12"].value == 27
    assert str(cpu_ws["C2"].value).startswith("=MOD(INT(")


# test custom program, custom initial ram and invalid opcode handling
def test_export_custom_program_and_errors(tmp_path: Path) -> None:
    out_file = tmp_path / "custom.xlsx"
    prog = [
        Instruction("LOAD", "AX", 0),
        Instruction("MOV", "BX", 3),
        Instruction("MUL", "AX", "BX"),
        Instruction("STORE", "AX", 4),
        Instruction("HLT"),
    ]
    saved = export_cpu_workbook(
        str(out_file),
        init_a=10,
        init_b=5,
        opcode="SUB",
        program=prog,
        initial_ram={0: 7},
    )
    wb = load_workbook(str(saved), data_only=False)
    cpu_ws = wb["CPU_RAM_Execution"]
    # ram addr 4 is at row 9 + 4 = 13, should hold 7 * 3 = 21
    assert cpu_ws["B13"].value == 21

    with pytest.raises(CPUValidationError):
        export_cpu_workbook(str(out_file), opcode="MOV")
    with pytest.raises(CPUValidationError):
        export_cpu_workbook(str(out_file), init_a=300)
