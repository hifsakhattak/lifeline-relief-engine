"""Unit tests for module E (radio logs): hand-made normal and boundary cases, and random
inputs compared with the trusted reference methods in tests/reference.py."""
import random

import pytest

import reference as ref
from lifeline.modules import radio


@pytest.mark.parametrize("text,pat", [("AAAA", "AA"), ("ABABABA", "ABA"), ("XYZ", "Q"),
                                      ("AB_AB_AB", "AB_AB"), ("A", "A")])
def test_search_overlaps(text, pat):
    expect = ref.find_all_builtin(text, pat)
    assert radio.kmp_search(text, pat)["positions"] == expect
    assert radio.naive_search(text, pat)["positions"] == expect


@pytest.mark.parametrize("seed", range(30))
def test_search_random(seed):
    rnd = random.Random(seed)
    text = "".join(rnd.choice("AB_") for _ in range(rnd.randint(1, 300)))
    pat = "".join(rnd.choice("AB_") for _ in range(rnd.randint(1, 6)))
    expect = ref.find_all_builtin(text, pat)
    assert radio.search(text, pat)["positions"] == expect
    assert radio.search(text, pat, "naive")["positions"] == expect


@pytest.mark.parametrize("a,b", [("KITTEN", "SITTING"), ("", "ABC"), ("ABC", ""), ("SAME", "SAME"),
                                 ("A_B-C", "AB-C9")])
def test_edit_distance_and_script(a, b):
    r = radio.compare(a, b)
    assert r["distance"] == ref.edit_distance_recursive(a, b) == radio.edit_two_rows(a, b)["distance"]
    assert radio.apply_script(a, r["script"]) == b and radio.script_cost(r["script"]) == r["distance"]


@pytest.mark.parametrize("seed", range(20))
def test_edit_random(seed):
    rnd = random.Random(seed)
    a = "".join(rnd.choice("ABC") for _ in range(rnd.randint(0, 25)))
    b = "".join(rnd.choice("ABC") for _ in range(rnd.randint(0, 25)))
    r = radio.edit_script(a, b)
    assert r["distance"] == ref.edit_distance_recursive(a, b)
    assert radio.apply_script(a, r["script"]) == b


def test_huffman_known_example_and_prefix_free():
    text = "A" * 45 + "B" * 13 + "C" * 12 + "D" * 16 + "E" * 9 + "F" * 5
    h = radio.huffman(text)
    assert h["total_bits"] == 224 and radio.is_prefix_free(h["codes"])
    sf = radio.shannon_fano(text)
    assert radio.is_prefix_free(sf["codes"]) and sf["total_bits"] >= h["total_bits"]
    assert len(radio.encode(text, h["codes"])) == h["total_bits"]


def test_huffman_single_symbol_and_empty():
    assert radio.huffman("AAAA")["total_bits"] == 4
    assert radio.huffman("")["total_bits"] == 0
