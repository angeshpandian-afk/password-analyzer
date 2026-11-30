"""Random password suggestions.

Uses Python's `secrets` module, which draws from the operating system's secure
random source. The ordinary `random` module is predictable and must not be
used to create passwords.
"""
import math
import secrets
import string

from .wordlist import WORD_LIST

AMBIGUOUS = set("Il1O0|")
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?"


def random_password(length=18, lower=True, upper=True, digits=True,
                    symbols=True, avoid_ambiguous=True):
    if not 12 <= length <= 64:
        raise ValueError("Length must be between 12 and 64.")
    chosen = [s for on, s in [(lower, string.ascii_lowercase),
                              (upper, string.ascii_uppercase),
                              (digits, string.digits), (symbols, SYMBOLS)] if on]
    if not chosen:
        raise ValueError("Select at least one character type.")
    if avoid_ambiguous:
        chosen = ["".join(c for c in s if c not in AMBIGUOUS) for s in chosen]
    pool = "".join(chosen)
    # Redraw until every selected type appears (keeps the choice uniform)
    while True:
        pw = "".join(secrets.choice(pool) for _ in range(length))
        if all(any(c in s for c in pw) for s in chosen):
            return {"password": pw, "bits": round(length * math.log2(len(pool)), 1)}


def passphrase(words=6, separator="-", capitalize=True, number=True):
    if not 4 <= words <= 10:
        raise ValueError("Word count must be between 4 and 10.")
    if separator not in ("-", ".", "_", " "):
        raise ValueError("Unsupported separator.")
    picked = [secrets.choice(WORD_LIST) for _ in range(words)]
    bits = words * math.log2(len(WORD_LIST))
    if capitalize:
        picked = [w.capitalize() for w in picked]  # readability only
    if number:
        i = secrets.randbelow(words)
        picked[i] += str(secrets.randbelow(90) + 10)
        bits += math.log2(90 * words)
    return {"password": separator.join(picked), "bits": round(bits, 1)}


def suggestions():
    """One suggestion of each style, shown next to every analysis."""
    return [
        {"type": "Random (maximum strength)", **random_password(18)},
        {"type": "Letters and numbers (for sites that reject symbols)",
         **random_password(18, symbols=False)},
        {"type": "Passphrase (easier to remember)", **passphrase(6)},
    ]
