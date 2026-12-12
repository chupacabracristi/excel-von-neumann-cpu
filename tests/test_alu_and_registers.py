"""Unit tests for 8-bit registers and the gate-level 8-bit ALU."""

import pytest
from src.logic_framework.alu_and_registers import (
    ALU8Bit,
    Register8Bit,
    bitwise_and_8bit,
    bitwise_not_8bit,
    bitwise_or_8bit,
    bitwise_xor_8bit,
    divide_8bit,
    multiply_8bit,
    subtract_8bit,
)
from src.logic_framework.gates_and_adders import bits8_to_int, int_to_bits8


def test_register_8bit() -> None:
    reg = Register8Bit("AX", 42)
    assert reg.name == "AX"
    assert reg.read_int() == 42
    assert reg.read_bits() == int_to_bits8(42)

    reg.write_int(128)
    assert reg.read_int() == 128

    reg.write_bits(int_to_bits8(7))
    assert reg.read_int() == 7

    reg.reset()
    assert reg.read_int() == 0


def test_bitwise_operations() -> None:
    a = int_to_bits8(0b11001010)
    b = int_to_bits8(0b10101100)
    assert bits8_to_int(bitwise_not_8bit(a)) == 0b00110101
    assert bits8_to_int(bitwise_and_8bit(a, b)) == 0b10001000
    assert bits8_to_int(bitwise_or_8bit(a, b)) == 0b11101110
    assert bits8_to_int(bitwise_xor_8bit(a, b)) == 0b01100110

    with pytest.raises(ValueError):
        bitwise_not_8bit([0, 1])


def test_arithmetic_sub_mul_div() -> None:
    # Subtraction with and without borrow
    diff, borrow = subtract_8bit(int_to_bits8(50), int_to_bits8(20))
    assert bits8_to_int(diff) == 30 and borrow == 0

    diff_b, borrow_b = subtract_8bit(int_to_bits8(20), int_to_bits8(50))
    assert bits8_to_int(diff_b) == 226 and borrow_b == 1

    # Multiplication without and with overflow
    prod, ov = multiply_8bit(int_to_bits8(12), int_to_bits8(5))
    assert bits8_to_int(prod) == 60 and ov == 0

    prod_ov, ov_flag = multiply_8bit(int_to_bits8(20), int_to_bits8(20))
    assert bits8_to_int(prod_ov) == 144 and ov_flag == 1

    # Division and zero division error
    q, r = divide_8bit(int_to_bits8(25), int_to_bits8(4))
    assert bits8_to_int(q) == 6 and bits8_to_int(r) == 1

    q2, r2 = divide_8bit(int_to_bits8(255), int_to_bits8(200))
    assert bits8_to_int(q2) == 1 and bits8_to_int(r2) == 55

    with pytest.raises(ZeroDivisionError):
        divide_8bit(int_to_bits8(10), int_to_bits8(0))


def test_alu_execution_and_errors() -> None:
    alu = ALU8Bit()
    a, b = int_to_bits8(15), int_to_bits8(5)

    assert bits8_to_int(alu.execute("ADD", a, b).result) == 20
    assert bits8_to_int(alu.execute("SUB", a, b).result) == 10
    assert alu.execute("SUB", a, a).zero_flag == 1
    assert bits8_to_int(alu.execute("MUL", a, b).result) == 75

    div_res = alu.execute("DIV", a, b)
    assert bits8_to_int(div_res.result) == 3
    assert div_res.remainder is not None and bits8_to_int(div_res.remainder) == 0

    assert bits8_to_int(alu.execute("AND", a, b).result) == (15 & 5)
    assert bits8_to_int(alu.execute("OR", a, b).result) == (15 | 5)
    assert bits8_to_int(alu.execute("XOR", a, b).result) == (15 ^ 5)
    assert bits8_to_int(alu.execute("NOT", a).result) == (255 - 15)

    with pytest.raises(ValueError):
        alu.execute("ADD", a)
    with pytest.raises(ValueError):
        alu.execute("MOD", a, b)
