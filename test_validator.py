"""Tests for the Traffic Light Sequence Validator.  Run: python test_validator.py"""
import random
import unittest

from traffic_light_validator import (
    ALPHABET, DFA, FIXED_CASES, TRAP, random_case, tokenize, validate,
)


class TestFixedCases(unittest.TestCase):
    def test_fixed_cases(self):
        for text, expected in FIXED_CASES:
            with self.subTest(text=text):
                self.assertEqual(validate(text).valid, expected)


class TestStartingPoints(unittest.TestCase):
    def test_can_start_at_green(self):
        self.assertTrue(validate("GREEN YELLOW RED").valid)

    def test_can_start_at_yellow(self):
        self.assertTrue(validate("YELLOW RED GREEN").valid)

    def test_no_yellow_start_mode(self):
        dfa = DFA((("RED", "GREEN")))
        self.assertTrue(validate("GREEN YELLOW", dfa).valid)
        res = validate("YELLOW RED", dfa)
        self.assertFalse(res.valid)
        self.assertEqual(res.error_index, 1)


class TestErrors(unittest.TestCase):
    def test_unknown_token_position(self):
        res = validate("RED GREEN BLUE")
        self.assertFalse(res.valid)
        self.assertEqual(res.error_index, 3)
        self.assertIn("BLUE", res.message)

    def test_bad_transition_reports_expected(self):
        res = validate("RED GREEN RED")
        self.assertEqual(res.error_index, 3)
        self.assertIn("Expected: YELLOW", res.message)

    def test_empty_rejected(self):
        self.assertFalse(validate("").valid)


class TestStrictMode(unittest.TestCase):
    def test_strict_requires_full_cycles(self):
        self.assertTrue(validate("GREEN YELLOW RED", strict=True).valid)
        self.assertFalse(validate("RED GREEN", strict=True).valid)
        self.assertTrue(validate("RED GREEN YELLOW RED GREEN YELLOW", strict=True).valid)


class TestLexer(unittest.TestCase):
    def test_separators_and_case(self):
        self.assertEqual(tokenize("Red,green ->  YELLOW"), ["RED", "GREEN", "YELLOW"])


class TestDFAStructure(unittest.TestCase):
    def test_deterministic_and_total(self):
        dfa = DFA()
        for state, row in dfa.delta.items():
            self.assertEqual(set(row), set(ALPHABET), state)

    def test_trap_is_absorbing(self):
        dfa = DFA()
        self.assertTrue(all(v == TRAP for v in dfa.delta[TRAP].values()))


class TestRandomAgainstOracle(unittest.TestCase):
    def _run(self, starts, strict, n=3000):
        rng = random.Random(302)
        dfa = DFA(starts)
        for _ in range(n):
            text, expected = random_case(rng, dfa.starts, strict)
            self.assertEqual(validate(text, dfa, strict).valid, expected, repr(text))

    def test_default(self):
        self._run(ALPHABET, False)

    def test_strict(self):
        self._run(ALPHABET, True)

    def test_no_yellow_start(self):
        self._run(("RED", "GREEN"), False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
