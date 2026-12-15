# builds the actual excel workbook with real cell formulas for the 8bit cpu

from pathlib import Path
from typing import Dict, List, Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from src.logic_framework.gates_and_adders import int_to_bits8
from src.services.cpu_machine import Instruction, VonNeumannCPU
from src.validators.cpu_validator import CPUValidationError, CPUValidator

SHEET_ALU_OPS = ("ADD", "SUB", "AND", "OR", "XOR", "NOT")


# quick helper so headers dont look plain
def _style_header(ws, row: int, max_col: int) -> None:
    bold = Font(bold=True, color="FFFFFF")
    fill = PatternFill(start_color="2B3A55", end_color="2B3A55", fill_type="solid")
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = bold
        cell.fill = fill


# sheet 1 has truth tables and live gate formulas plus half and full adders
def build_gates_sheet(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "Gates_and_Adders"

    ws.append(["Input A", "Input B", "Carry In", "NOT A", "AND", "OR", "XOR (from gates)", "Half Sum", "Half Carry", "Full Sum", "Full Carry"])
    _style_header(ws, 1, 11)

    # all 8 combinations for 3 input bits
    row_idx = 2
    for a in (0, 1):
        for b in (0, 1):
            for cin in (0, 1):
                ws.cell(row=row_idx, column=1, value=a)
                ws.cell(row=row_idx, column=2, value=b)
                ws.cell(row=row_idx, column=3, value=cin)
                # basic gates built with simple excel formulas
                ws.cell(row=row_idx, column=4, value=f"=1-A{row_idx}")
                ws.cell(row=row_idx, column=5, value=f"=IF(AND(A{row_idx}=1,B{row_idx}=1),1,0)")
                ws.cell(row=row_idx, column=6, value=f"=IF(OR(A{row_idx}=1,B{row_idx}=1),1,0)")
                # xor using and/or/not logic
                ws.cell(row=row_idx, column=7, value=f"=IF(OR(AND(A{row_idx}=1,1-B{row_idx}=1),AND(1-A{row_idx}=1,B{row_idx}=1)),1,0)")
                # half adder takes xor for sum and and for carry
                ws.cell(row=row_idx, column=8, value=f"=G{row_idx}")
                ws.cell(row=row_idx, column=9, value=f"=E{row_idx}")
                # full adder chains the half adder output with carry in
                ws.cell(row=row_idx, column=10, value=f"=IF(H{row_idx}<>C{row_idx},1,0)")
                ws.cell(row=row_idx, column=11, value=f"=IF(OR(I{row_idx}=1,AND(H{row_idx}=1,C{row_idx}=1)),1,0)")
                row_idx += 1

    for col in range(1, 12):
        ws.column_dimensions[get_column_letter(col)].width = 14


# sheet 2 is the 8bit alu with chained full adders and opcode selector
def build_alu_sheet(wb: Workbook, init_a: int, init_b: int, opcode: str) -> None:
    ws = wb.create_sheet("ALU_8Bit")
    ws.append(["Signal", "b7", "b6", "b5", "b4", "b3", "b2", "b1", "b0", "Decimal"])
    _style_header(ws, 1, 10)

    bits_a = int_to_bits8(init_a)
    bits_b = int_to_bits8(init_b)

    # helper to build decimal conversion formula from cols B..I
    def dec_formula(r: int) -> str:
        weights = [128, 64, 32, 16, 8, 4, 2, 1]
        terms = [f"{get_column_letter(2 + i)}{r}*{weights[i]}" for i in range(8)]
        return "=" + "+".join(terms)

    # row 2 = operand A, row 3 = operand B
    ws.append(["Operand A"] + bits_a + [dec_formula(2)])
    ws.append(["Operand B"] + bits_b + [dec_formula(3)])

    # row 4 = ripple carry chain for ADD (col I is lsb, col B is msb)
    ws.cell(row=4, column=1, value="ADD Carry")
    ws.cell(row=5, column=1, value="ADD Result")
    for idx in range(7, -1, -1):
        col = 2 + idx
        col_let = get_column_letter(col)
        cin_ref = "0" if idx == 7 else f"{get_column_letter(col + 1)}4"
        # full adder sum and carry out
        ws.cell(row=5, column=col, value=f"=MOD({col_let}2+{col_let}3+{cin_ref},2)")
        ws.cell(row=4, column=col, value=f"=IF({col_let}2+{col_let}3+{cin_ref}>=2,1,0)")
    ws.cell(row=5, column=10, value=dec_formula(5))

    # row 6 = bitwise NOT of B, row 7 = SUB carry, row 8 = SUB result (twos complement)
    ws.cell(row=6, column=1, value="NOT B")
    ws.cell(row=7, column=1, value="SUB Carry")
    ws.cell(row=8, column=1, value="SUB Result")
    for idx in range(7, -1, -1):
        col = 2 + idx
        col_let = get_column_letter(col)
        ws.cell(row=6, column=col, value=f"=1-{col_let}3")
        cin_ref = "1" if idx == 7 else f"{get_column_letter(col + 1)}7"
        ws.cell(row=8, column=col, value=f"=MOD({col_let}2+{col_let}6+{cin_ref},2)")
        ws.cell(row=7, column=col, value=f"=IF({col_let}2+{col_let}6+{cin_ref}>=2,1,0)")
    ws.cell(row=8, column=10, value=dec_formula(8))

    # rows 9..12 bitwise AND, OR, XOR, NOT A
    ws.cell(row=9, column=1, value="AND Result")
    ws.cell(row=10, column=1, value="OR Result")
    ws.cell(row=11, column=1, value="XOR Result")
    ws.cell(row=12, column=1, value="NOT A Result")
    for idx in range(8):
        col = 2 + idx
        c = get_column_letter(col)
        ws.cell(row=9, column=col, value=f"=IF(AND({c}2=1,{c}3=1),1,0)")
        ws.cell(row=10, column=col, value=f"=IF(OR({c}2=1,{c}3=1),1,0)")
        ws.cell(row=11, column=col, value=f"=IF({c}2<>{c}3,1,0)")
        ws.cell(row=12, column=col, value=f"=1-{c}2")
    for r in (9, 10, 11, 12):
        ws.cell(row=r, column=10, value=dec_formula(r))

    # opcode selector and active ALU output mux on row 15
    ws.cell(row=14, column=1, value="Selected Opcode")
    ws.cell(row=14, column=2, value=opcode)
    ws.cell(row=15, column=1, value="ALU Output")
    for idx in range(8):
        col = 2 + idx
        c = get_column_letter(col)
        ws.cell(
            row=15,
            column=col,
            value=(
                f'=IF($B$14="ADD",{c}5,IF($B$14="SUB",{c}8,'
                f'IF($B$14="AND",{c}9,IF($B$14="OR",{c}10,'
                f'IF($B$14="XOR",{c}11,{c}12)))))'
            ),
        )
    ws.cell(row=15, column=10, value=dec_formula(15))
    ws.cell(row=16, column=1, value="Zero Flag")
    ws.cell(row=16, column=2, value="=IF(J15=0,1,0)")

    ws.column_dimensions["A"].width = 18
    for col in range(2, 11):
        ws.column_dimensions[get_column_letter(col)].width = 10


# sheet 3 maps registers, ram cells and execution trace of a program
def build_cpu_ram_sheet(
    wb: Workbook, cpu: VonNeumannCPU, trace: List[Dict[str, object]]
) -> None:
    ws = wb.create_sheet("CPU_RAM_Execution")

    ws.append(["Register", "Decimal", "b7", "b6", "b5", "b4", "b3", "b2", "b1", "b0"])
    _style_header(ws, 1, 10)

    # convert decimal register values to binary using excel formulas
    divisors = [128, 64, 32, 16, 8, 4, 2, 1]
    for r_offset, (name, val) in enumerate(cpu.eu.snapshot().items(), start=2):
        ws.cell(row=r_offset, column=1, value=name)
        ws.cell(row=r_offset, column=2, value=val)
        for bit_idx, div in enumerate(divisors):
            ws.cell(row=r_offset, column=3 + bit_idx, value=f"=MOD(INT($B{r_offset}/{div}),2)")

    # ram dump starting at row 8
    ws.cell(row=8, column=1, value="RAM Addr")
    ws.cell(row=8, column=2, value="Value (Dec)")
    for i in range(8):
        ws.cell(row=8, column=3 + i, value=f"b{7 - i}")
    _style_header(ws, 8, 10)

    for addr, val in enumerate(cpu.ram.dump()):
        row = 9 + addr
        ws.cell(row=row, column=1, value=addr)
        ws.cell(row=row, column=2, value=val)
        for bit_idx, div in enumerate(divisors):
            ws.cell(row=row, column=3 + bit_idx, value=f"=MOD(INT($B{row}/{div}),2)")

    # execution trace table on the right side (columns L..R)
    trace_headers = ["Cycle", "PC", "IR", "AX", "BX", "CX", "DX"]
    for idx, text in enumerate(trace_headers, start=12):
        ws.cell(row=1, column=idx, value=text)
    bold = Font(bold=True, color="FFFFFF")
    fill = PatternFill(start_color="2B3A55", end_color="2B3A55", fill_type="solid")
    for col in range(12, 19):
        c = ws.cell(row=1, column=col)
        c.font = bold
        c.fill = fill

    for step_idx, entry in enumerate(trace, start=1):
        row = 1 + step_idx
        regs = entry["registers"]
        ws.cell(row=row, column=12, value=step_idx)
        ws.cell(row=row, column=13, value=entry["pc"])
        ws.cell(row=row, column=14, value=entry["ir"])
        ws.cell(row=row, column=15, value=regs["AX"])
        ws.cell(row=row, column=16, value=regs["BX"])
        ws.cell(row=row, column=17, value=regs["CX"])
        ws.cell(row=row, column=18, value=regs["DX"])

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["N"].width = 16


# main entry to validate everything, run the demo program and save the xlsx file
def export_cpu_workbook(
    output_path: str,
    init_a: int = 42,
    init_b: int = 15,
    opcode: str = "ADD",
    program: Optional[List[Instruction]] = None,
    initial_ram: Optional[Dict[int, int]] = None,
) -> Path:
    val_a = CPUValidator.validate_byte(init_a, "Operand A")
    val_b = CPUValidator.validate_byte(init_b, "Operand B")
    op = CPUValidator.validate_opcode(opcode)
    if op not in SHEET_ALU_OPS:
        raise CPUValidationError(f"ALU sheet opcode must be one of {SHEET_ALU_OPS}.")

    cpu = VonNeumannCPU(ram_size=16)
    if initial_ram is not None:
        for addr, val in initial_ram.items():
            cpu.ram.write_int(addr, val)

    # default demo program if nothing was passed in
    if program is None:
        cpu.ram.write_int(0, val_a)
        cpu.ram.write_int(1, val_b)
        program = [
            Instruction("LOAD", "AX", 0),
            Instruction("LOAD", "BX", 1),
            Instruction("MOV", "CX", "AX"),
            Instruction("ADD", "AX", "BX"),
            Instruction("STORE", "AX", 2),
            Instruction("SUB", "CX", "BX"),
            Instruction("STORE", "CX", 3),
            Instruction("HLT"),
        ]

    trace = cpu.run(program)

    wb = Workbook()
    build_gates_sheet(wb)
    build_alu_sheet(wb, val_a, val_b, op)
    build_cpu_ram_sheet(wb, cpu, trace)

    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(dest))
    return dest
