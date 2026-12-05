#!/usr/bin/env python3
"""
Traffic Light Sequence Validator
A DFA-based lexical analyzer for validating traffic signal sequences.

CS302 - Automata Theory and Formal Languages | MCO 1

Formal definition
-----------------
M = (Q, Sigma, delta, q_s, F)
  Q     = {q_s, q_R, q_G, q_Y, q_trap}
  Sigma = {RED, GREEN, YELLOW}
  q_s   = start state (non-accepting, so empty input is rejected)
  F     = {q_R, q_G, q_Y}
  delta : see TRANSITION TABLE below (printed with --table)

Language: every non-empty contiguous piece of the repeating cycle
          RED -> GREEN -> YELLOW -> RED -> ...
so a sequence may START at RED, GREEN, or YELLOW; after the first token the
cycle order is enforced.

Pipeline: raw text -> Lexer (uppercase, split, token check) -> DFA -> result

Usage
-----
  python traffic_light_validator.py                      interactive mode
  python traffic_light_validator.py -s "GREEN YELLOW RED"
  python traffic_light_validator.py -f inputs.txt        batch mode
  python traffic_light_validator.py --demo 15            random varied inputs
  python traffic_light_validator.py --table              show transition table
Options: --strict, --no-yellow-start, --trace, --seed N
"""

import argparse
import random
import re
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

# --------------------------------------------------------------------------
# Alphabet and states
# --------------------------------------------------------------------------
RED, GREEN, YELLOW = "RED", "GREEN", "YELLOW"
CYCLE = (RED, GREEN, YELLOW)          # order of the real traffic light cycle
ALPHABET = CYCLE

START, Q_R, Q_G, Q_Y, TRAP = "q_s", "q_R", "q_G", "q_Y", "q_trap"
ACCEPTING = frozenset({Q_R, Q_G, Q_Y})

STATE_SIGNAL = {Q_R: RED, Q_G: GREEN, Q_Y: YELLOW}   # signal each state means
EXPECTED_AFTER = {Q_R: GREEN, Q_G: YELLOW, Q_Y: RED}  # only legal next token


def build_delta(starts: Sequence[str] = ALPHABET) -> Dict[str, Dict[str, str]]:
    """Build the transition function. `starts` = tokens allowed as first token."""
    to_state = {RED: Q_R, GREEN: Q_G, YELLOW: Q_Y}
    delta: Dict[str, Dict[str, str]] = {
        START: {t: (to_state[t] if t in starts else TRAP) for t in ALPHABET},
        Q_R: {RED: TRAP, GREEN: Q_G, YELLOW: TRAP},
        Q_G: {RED: TRAP, GREEN: TRAP, YELLOW: Q_Y},
        Q_Y: {RED: Q_R, GREEN: TRAP, YELLOW: TRAP},
        TRAP: {t: TRAP for t in ALPHABET},
    }
    return delta


class DFA:
    """Deterministic finite automaton for traffic light sequences."""

    def __init__(self, starts: Sequence[str] = ALPHABET):
        self.starts = tuple(t for t in CYCLE if t in starts)
        self.delta = build_delta(self.starts)
        self.start = START
        self.accepting = ACCEPTING

    def step(self, state: str, token: str) -> str:
        return self.delta[state][token]

    def table(self) -> str:
        """Pretty transition table (for documentation / demo)."""
        rows = [START, Q_R, Q_G, Q_Y, TRAP]
        head = f"{'State':<10}" + "".join(f"{t:<10}" for t in ALPHABET)
        lines = [head, "-" * len(head)]
        for s in rows:
            tag = ""
            if s == self.start:
                tag += ">"
            if s in self.accepting:
                tag += "*"
            lines.append(
                f"{(tag + ' ' if tag else '') + s:<10}"
                + "".join(f"{self.delta[s][t]:<10}" for t in ALPHABET)
            )
        lines.append("(> start state, * accepting state)")
        return "\n".join(lines)


# --------------------------------------------------------------------------
# Lexer
# --------------------------------------------------------------------------
# Separators: whitespace, commas, semicolons, pipes, '->', '=>', unicode arrow
_SEPARATORS = re.compile(r"(?:\s|,|;|\||->|=>|\u2192|>)+")


def tokenize(text: str) -> List[str]:
    """Uppercase the input and split it into raw tokens."""
    return [t for t in _SEPARATORS.split(text.strip().upper()) if t]


# --------------------------------------------------------------------------
# Validator
# --------------------------------------------------------------------------
@dataclass
class Result:
    valid: bool
    message: str
    tokens: List[str] = field(default_factory=list)
    # each step: (token, from_state, to_state); to_state == "ERROR" for lexer errors
    trace: List[Tuple[str, str, str]] = field(default_factory=list)
    error_index: Optional[int] = None  # 1-based position of the offending token


def validate(text: str, dfa: Optional[DFA] = None, strict: bool = False) -> Result:
    """
    Validate one input string.

    strict=True additionally requires a COMPLETE cycle count (number of tokens
    must be a multiple of 3). This is a length check on top of the DFA; as a
    pure DFA it would need extra states that count tokens modulo 3.
    """
    dfa = dfa or DFA()
    tokens = tokenize(text)

    if not tokens:
        return Result(False, "No input: enter at least one traffic light signal.")

    state = dfa.start
    trace: List[Tuple[str, str, str]] = []

    for i, tok in enumerate(tokens, start=1):
        # --- lexical check: is the token in the alphabet? ---
        if tok not in ALPHABET:
            trace.append((tok, state, "ERROR"))
            return Result(
                False,
                f"Lexical error at token #{i}: '{tok}' is not a valid signal "
                f"(expected RED, GREEN or YELLOW).",
                tokens, trace, i,
            )

        # --- DFA transition ---
        nxt = dfa.step(state, tok)
        trace.append((tok, state, nxt))

        if nxt == TRAP:
            if state == dfa.start:
                allowed = ", ".join(dfa.starts)
                msg = (f"Invalid start at token #{i}: {tok} is not a permitted "
                       f"first signal. Allowed starts: {allowed}.")
            else:
                msg = (f"Invalid transition at token #{i}: {tok} cannot follow "
                       f"{STATE_SIGNAL[state]}. Expected: {EXPECTED_AFTER[state]}.")
            return Result(False, msg, tokens, trace, i)

        state = nxt

    if state not in dfa.accepting:  # defensive; unreachable for non-empty input
        return Result(False, "Sequence ended in a non-accepting state.", tokens, trace)

    if strict and len(tokens) % 3 != 0:
        return Result(
            False,
            f"Incomplete cycle: {len(tokens)} signal(s) entered, but strict mode "
            f"needs a multiple of 3. Next expected: {EXPECTED_AFTER[state]}.",
            tokens, trace, len(tokens),
        )

    return Result(
        True,
        f"Valid sequence ({len(tokens)} signal(s), follows RED -> GREEN -> YELLOW cycle).",
        tokens, trace,
    )


def format_trace(result: Result) -> str:
    if not result.trace:
        return "(no steps)"
    parts = [result.trace[0][1]]  # starting state
    for tok, _frm, to in result.trace:
        if to == "ERROR":
            parts.append(f"--{tok}--> [rejected by lexer]")
        else:
            parts.append(f"--{tok}--> {to}")
    return " ".join(parts)


def report(text: str, result: Result, show_trace: bool = False) -> str:
    verdict = "VALID" if result.valid else "INVALID"
    lines = [f"Input : {text!r}", f"Result: {verdict}", f"Reason: {result.message}"]
    if show_trace:
        lines.append(f"Trace : {format_trace(result)}")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Independent oracle + random test generation
# --------------------------------------------------------------------------
def oracle(tokens: Sequence[str], starts: Sequence[str] = ALPHABET,
           strict: bool = False) -> bool:
    """Expected answer computed with plain cycle arithmetic (NOT the DFA)."""
    up = [t.upper() for t in tokens]
    if not up or any(t not in CYCLE for t in up) or up[0] not in starts:
        return False
    if strict and len(up) % 3:
        return False
    return all(CYCLE.index(b) == (CYCLE.index(a) + 1) % 3 for a, b in zip(up, up[1:]))


_UNKNOWN_TOKENS = ["BLUE", "ORANGE", "PURPLE", "WHITE", "AMBER", "123", "STOP", "GO"]


def _gen_valid(rng: random.Random, starts: Sequence[str], strict: bool) -> List[str]:
    start = rng.choice([c for c in CYCLE if c in starts])
    n = 3 * rng.randint(1, 4) if strict and rng.random() < 0.7 else rng.randint(1, 12)
    i = CYCLE.index(start)
    return [CYCLE[(i + k) % 3] for k in range(n)]


def _mutate(rng: random.Random, toks: List[str]) -> List[str]:
    toks = list(toks)
    kind = rng.choice(["swap", "delete", "unknown", "duplicate", "replace", "reverse"])
    if kind == "swap" and len(toks) >= 2:
        i = rng.randrange(len(toks) - 1)
        toks[i], toks[i + 1] = toks[i + 1], toks[i]
    elif kind == "delete" and toks:
        del toks[rng.randrange(len(toks))]
    elif kind == "unknown":
        toks.insert(rng.randint(0, len(toks)), rng.choice(_UNKNOWN_TOKENS))
    elif kind == "duplicate" and toks:
        i = rng.randrange(len(toks))
        toks.insert(i, toks[i])
    elif kind == "replace" and toks:
        i = rng.randrange(len(toks))
        toks[i] = rng.choice([c for c in CYCLE if c != toks[i]])
    elif kind == "reverse":
        toks.reverse()
    return toks


def _render(rng: random.Random, toks: List[str]) -> str:
    """Turn tokens into varied text: random case style and separators."""
    sep = rng.choice([" ", " ", ", ", " -> ", "  ", " | "])
    style = rng.choice(["upper", "lower", "title", "mixed"])

    def case(t: str) -> str:
        if style == "upper":
            return t.upper()
        if style == "lower":
            return t.lower()
        if style == "title":
            return t.title()
        return "".join(c.upper() if rng.random() < 0.5 else c.lower() for c in t)

    return sep.join(case(t) for t in toks)


def random_case(rng: random.Random, starts: Sequence[str] = ALPHABET,
                strict: bool = False) -> Tuple[str, bool]:
    """Return (input_text, expected_validity)."""
    toks = _gen_valid(rng, starts, strict)
    if rng.random() > 0.35:                      # ~65% get 1-2 defects
        for _ in range(rng.randint(1, 2)):
            toks = _mutate(rng, toks)
    return _render(rng, toks), oracle(toks, starts, strict)


# Hand-written cases for the DEFAULT mode (any start, not strict)
FIXED_CASES: List[Tuple[str, bool]] = [
    ("RED GREEN YELLOW", True),
    ("GREEN YELLOW RED", True),
    ("YELLOW RED GREEN", True),
    ("RED GREEN YELLOW RED GREEN YELLOW", True),
    ("GREEN YELLOW RED GREEN", True),
    ("RED", True),
    ("red green yellow", True),
    ("Green, Yellow, Red", True),
    ("RED -> GREEN -> YELLOW", True),
    ("RED YELLOW GREEN", False),
    ("RED GREEN RED", False),
    ("GREEN RED", False),
    ("YELLOW GREEN", False),
    ("RED RED", False),
    ("RED BLUE YELLOW", False),
    ("GREEN BLUE", False),
    ("", False),
    ("   ", False),
]


def run_demo(n: int, seed: Optional[int], dfa: DFA, strict: bool, show_trace: bool) -> int:
    rng = random.Random(seed)
    mismatches = 0
    print(f"Random demo: {n} generated inputs (seed={seed})\n")
    for k in range(1, n + 1):
        text, expected = random_case(rng, dfa.starts, strict)
        res = validate(text, dfa, strict)
        ok = res.valid == expected
        mismatches += not ok
        print(f"[{k:02d}] {'PASS' if ok else 'FAIL'}  expected="
              f"{'VALID' if expected else 'INVALID':<7} got="
              f"{'VALID' if res.valid else 'INVALID':<7}")
        print("     " + report(text, res, show_trace).replace("\n", "\n     "))
        print()
    print(f"Summary: {n - mismatches}/{n} matched the independent oracle.")
    return mismatches


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def run_batch(path: str, dfa: DFA, strict: bool, show_trace: bool) -> None:
    valid_count = total = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.strip().startswith("#"):
                continue
            total += 1
            res = validate(line, dfa, strict)
            valid_count += res.valid
            print(report(line, res, show_trace))
            print()
    print(f"Checked {total} sequence(s): {valid_count} valid, {total - valid_count} invalid.")


def interactive(dfa: DFA, strict: bool, show_trace: bool) -> None:
    print("Traffic Light Sequence Validator (type 'quit' to exit)")
    print("Enter signals like: GREEN YELLOW RED GREEN   (case-insensitive)\n")
    while True:
        try:
            text = input("sequence> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.strip().lower() in {"quit", "exit", "q"}:
            break
        print(report(text, validate(text, dfa, strict), show_trace))
        print()


def main(argv: Optional[Sequence[str]] = None) -> int:
    p = argparse.ArgumentParser(description="DFA-based Traffic Light Sequence Validator")
    p.add_argument("-s", "--sequence", help="validate a single sequence")
    p.add_argument("-f", "--file", help="validate every line of a text file")
    p.add_argument("--demo", type=int, metavar="N", help="run N random generated inputs")
    p.add_argument("--table", action="store_true", help="print the DFA transition table")
    p.add_argument("--strict", action="store_true",
                   help="require complete cycles (token count multiple of 3)")
    p.add_argument("--no-yellow-start", action="store_true",
                   help="only RED or GREEN may start a sequence")
    p.add_argument("--trace", action="store_true", help="show the state path")
    p.add_argument("--seed", type=int, help="seed for --demo (repeatable output)")
    a = p.parse_args(argv)

    starts = (RED, GREEN) if a.no_yellow_start else ALPHABET
    dfa = DFA(starts)

    if a.table:
        print(dfa.table())
        return 0
    if a.demo:
        return 1 if run_demo(a.demo, a.seed, dfa, a.strict, a.trace) else 0
    if a.sequence is not None:
        res = validate(a.sequence, dfa, a.strict)
        print(report(a.sequence, res, a.trace))
        return 0 if res.valid else 1
    if a.file:
        run_batch(a.file, dfa, a.strict, a.trace)
        return 0
    interactive(dfa, a.strict, a.trace)
    return 0


if __name__ == "__main__":
    sys.exit(main())
