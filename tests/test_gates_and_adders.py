"""Unit tests for fundamental logic gates and 8-bit binary adders."""

import pytest
from src.logic_framework.gates_and_adders import (
    bits8_to_int,
    full_adder,
    gate_and,
    gate_not,
    gate_or,
    gate_xor,
    half_adder,
    int_to_bits8,
    ripple_carry_adder_8bit,
)


def test_fundamental_gates_truth_tables() -> None:
    assert gate_not(0) == 1
    assert gate_not(1) == 0

    assert [gate_and(a, b) for a in (0, 1) for b in (0, 1)] == [0, 0, 0, 1]
    assert [gate_or(a, b) for a in (0, 1) for b in (0, 1)] == [0, 1, 1, 1]
    assert [gate_xor(a, b) for a in (0, 1) for b in (0, 1)] == [0, 1, 1, 0]

    for bad in (-1, 2, True, False):
        with pytest.raises(ValueError):
            gate_not(bad)


def test_half_and_full_adder() -> None:
    assert half_adder(0, 0) == (0, 0)
    assert half_adder(0, 1) == (1, 0)
    assert half_adder(1, 0) == (1, 0)
    assert half_adder(1, 1) == (0, 1)

    expected_full = {
        (0, 0, 0): (0, 0),
        (0, 0, 1): (1, 0),
        (0, 1, 0): (1, 0),
        (0, 1, 1): (0, 1),
        (1, 0, 0): (1, 0),
        (1, 0, 1): (0, 1),
        (1, 1, 0): (0, 1),
        (1, 1, 1): (1, 1),
    }
    for inputs, expected in expected_full.items():
        assert full_adder(*inputs) == expected


def test_8bit_conversions() -> None:
    assert int_to_bits8(0) == [0, 0, 0, 0, 0, 0, 0, 0]
    assert int_to_bits8(5) == [0, 0, 0, 0, 0, 1, 0, 1]
    assert int_to_bits8(255) == [1, 1, 1, 1, 1, 1, 1, 1]

    for val in (0, 1, 42, 128, 255):
        assert bits8_to_int(int_to_bits8(val)) == val

    for bad_val in (-1, 256, True, "5"):
        with pytest.raises(ValueError):
            int_to_bits8(bad_val)

    with pytest.raises(ValueError):
        bits8_to_int([0, 1, 0])
    with pytest.raises(ValueError):
        bits8_to_int([0, 0, 0, 0, 0, 0, 0, 2])


def test_ripple_carry_adder_8bit() -> None:
    # Standard addition without overflow: 42 + 15 = 57
    res, carry = ripple_carry_adder_8bit(int_to_bits8(42), int_to_bits8(15))
    assert bits8_to_int(res) == 57
    assert carry == 0

    # Addition with overflow: 200 + 100 = 300 -> 44 (mod 256), carry = 1
    res_ov, carry_ov = ripple_carry_adder_8bit(int_to_bits8(200), int_to_bits8(100))
    assert bits8_to_int(res_ov) == 44
    assert carry_ov == 1

    # Addition with carry_in = 1: 10 + 20 + 1 = 31
    res_cin, carry_cin = ripple_carry_adder_8bit(
        int_to_bits8(10), int_to_bits8(20), carry_in=1
    )
    assert bits8_to_int(res_cin) == 31
    assert carry_cin == 0

    with pytest.raises(ValueError):
        ripple_carry_adder_8bit([0] * 7, [0] * 8)
