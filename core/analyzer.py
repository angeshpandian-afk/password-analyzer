"""Password strength engine.

Pipeline: validate input -> character analysis -> common-password check ->
pattern detection -> pattern-aware entropy estimate -> score and rating ->
policy checklist -> recommendations.

The password is processed in memory only. It is never logged, stored, or
included in the returned result.
"""
import math
import re
import string

from .common import check_common, deleet
from .wordlist import WORDS

MAX_LENGTH = 128

KEYBOARD_ROWS = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm",
                 "1qaz2wsx3edc4rfv5tgb6yhn7ujm8ik9ol0p"]
SEQUENCES = [string.ascii_lowercase, string.digits]


def _char_info(pw):
    return {
        "lowercase": sum(c.islower() for c in pw),
        "uppercase": sum(c.isupper() for c in pw),
        "digits": sum(c.isdigit() for c in pw),
        "symbols": sum(not c.isalnum() for c in pw),
        "unique": len(set(pw)),
    }


def _pool_size(pw):
    pool = 0
    if re.search(r"[a-z]", pw):
        pool += 26
    if re.search(r"[A-Z]", pw):
        pool += 26
    if re.search(r"[0-9]", pw):
        pool += 10
    if any(c in string.punctuation or c == " " for c in pw):
        pool += 33
    if any(ord(c) > 127 for c in pw):
        pool += 100
    return pool or 1


def _runs(low, sources, minimum):
    """Spans that walk forwards or backwards along any source string."""
    lines = [s for src in sources for s in (src, src[::-1])]
    spans, i = [], 0
    while i < len(low):
        best = 0
        for j in range(i + minimum, len(low) + 1):
            if any(low[i:j] in line for line in lines):
                best = j - i
            else:
                break
        if best:
            spans.append((i, i + best))
            i += best
        else:
            i += 1
    return spans


def find_patterns(pw, personal=()):
    """Return (start, end, kind, bits): predictable parts and their guess cost."""
    low = pw.lower()
    plain = deleet(low)
    found = []

    for item in personal:
        for text in (low, plain):
            pos = text.find(item)
            if pos >= 0:
                found.append((pos, pos + len(item), "personal", 2.0))
                break
    # Dictionary words (longest first), including simple leetspeak
    for text in (low, plain):
        i = 0
        while i < len(text):
            for size in range(min(12, len(text) - i), 2, -1):
                if text[i:i + size] in WORDS:
                    found.append((i, i + size, "word", math.log2(len(WORDS))))
                    i += size - 1
                    break
            i += 1
    for m in re.finditer(r"(.)\1{2,}", low):
        found.append((m.start(), m.end(), "repeat", 7.0))
    for m in re.finditer(r"(.{2,}?)\1+", low):
        extra = len(m.group(1)) * math.log2(_pool_size(pw))
        found.append((m.start(), m.end(), "block", extra + 2))
    for s, e in _runs(low, SEQUENCES, 3):
        found.append((s, e, "sequence", 6.0))
    for s, e in _runs(low, KEYBOARD_ROWS, 4):
        found.append((s, e, "keyboard", 7.0))
    for m in re.finditer(r"(19\d\d|20\d\d)", low):
        found.append((m.start(), m.end(), "year", 7.0))
    return found


def estimate_entropy(pw, patterns):
    """Cheapest way to explain the password using patterns plus random characters."""
    per_char = math.log2(_pool_size(pw))
    best = [0.0] + [math.inf] * len(pw)
    used = [[] for _ in range(len(pw) + 1)]
    for end in range(1, len(pw) + 1):
        best[end], used[end] = best[end - 1] + per_char, used[end - 1]
        for s, e, kind, bits in patterns:
            if e == end and best[s] + bits < best[end]:
                best[end], used[end] = best[s] + bits, used[s] + [kind]
    return best[-1], set(used[-1])


def _format_time(seconds):
    if seconds < 1:
        return "less than a second"
    for limit, size, name in [(60, 1, "second"), (3600, 60, "minute"),
                              (86400, 3600, "hour"), (2592000, 86400, "day"),
                              (31536000, 2592000, "month"),
                              (31536000 * 100, 31536000, "year")]:
        if seconds < limit:
            n = int(seconds // size)
            return f"{n} {name}{'s' if n != 1 else ''}"
    return "more than 100 years"


def crack_times(bits):
    guesses = 2 ** min(bits, 200) / 2  # average case
    scenarios = [("Online attack, rate limited (10/sec)", 10),
                 ("Offline attack, slow hash (10 thousand/sec)", 1e4),
                 ("Offline attack, fast hash (10 billion/sec)", 1e10)]
    return [{"scenario": n, "time": _format_time(guesses / r)} for n, r in scenarios]


RATINGS = [(20, "Very Weak", "danger"), (40, "Weak", "danger"),
           (60, "Fair", "warning"), (80, "Strong", "info"),
           (101, "Very Strong", "success")]

PATTERN_TEXT = {
    "formula": ("Follows the predictable 'word + number' shape",
                "Names or words followed by a number or year are guessed early."),
    "personal": ("Contains your personal information",
                 "Remove your name, email, username or birth year."),
    "word": ("Contains dictionary words",
             "Use several unrelated random words (4 or more), or a random generator."),
    "repeat": ("Contains repeated characters",
               "Avoid repeats such as the same character three times."),
    "block": ("Repeats the same block of characters",
              "Repeating a chunk adds very little strength."),
    "sequence": ("Contains a sequence of letters or numbers",
                 "Avoid runs in alphabetical or numeric order."),
    "keyboard": ("Contains a keyboard pattern",
                 "Avoid keys that sit next to each other on the keyboard."),
    "year": ("Contains a year",
             "Years and dates are among the first things attackers try."),
}


def _personal_tokens(values):
    tokens = set()
    for value in values or []:
        for part in re.split(r"[\s@._\-/]+", str(value).lower()):
            if len(part) >= 3 and part not in {"com", "org", "net", "gmail", "yahoo"}:
                tokens.add(part)
    return tokens


def analyze(password, personal=None):
    if not isinstance(password, str) or not password:
        raise ValueError("Please enter a password.")
    if len(password) > MAX_LENGTH:
        raise ValueError(f"Password must be {MAX_LENGTH} characters or fewer.")

    info = _char_info(password)
    length = len(password)
    common = check_common(password)
    patterns = find_patterns(password, _personal_tokens(personal))
    bits, kinds = estimate_entropy(password, patterns)
    # Always report personal information, even if another pattern was cheaper
    if any(p[2] == "personal" for p in patterns):
        kinds.add("personal")
    if common["is_common"]:
        bits = min(bits, 10.0 if common["match"] == "exact" else 20.0)

    score = min(100, round(bits * 1.25))  # 80 bits or more = 100
    if length < 8:
        score = min(score, 25)
    elif length < 12:
        score = min(score, 59)
    if "personal" in kinds:
        score = min(score, 39)
    if common["is_common"]:
        score = min(score, 10 if common["match"] == "exact" else 30)

    # "Word + symbol + digits" (Name@2001) is a very common, guessable shape
    if re.fullmatch(r"[A-Za-z]+[\W_]{0,3}\d{1,8}[\W_]{0,3}", password):
        kinds.add("formula")
        bits = min(bits, 30.0)
        score = min(score, 38)
    rating, color = next((r, c) for limit, r, c in RATINGS if score < limit)

    classes = sum(bool(info[k]) for k in ("lowercase", "uppercase", "digits", "symbols"))
    complexity = [
        {"rule": "At least 12 characters", "passed": length >= 12},
        {"rule": "Has a lowercase letter", "passed": info["lowercase"] > 0},
        {"rule": "Has an uppercase letter", "passed": info["uppercase"] > 0},
        {"rule": "Has a number", "passed": info["digits"] > 0},
        {"rule": "Has a symbol or space", "passed": info["symbols"] > 0},
        {"rule": "Not a common password", "passed": not common["is_common"]},
        {"rule": "No sequence, repeat or keyboard pattern",
         "passed": not kinds & {"repeat", "block", "sequence", "keyboard"}},
        {"rule": "No personal information", "passed": "personal" not in kinds},
    ]
    nist = [
        {"rule": "15+ characters (password used on its own)", "passed": length >= 15},
        {"rule": "8+ characters (only as part of multi-factor login)", "passed": length >= 8},
        {"rule": "Not found in the local blocklist", "passed": not common["is_common"]},
    ]

    warnings, tips = [], []
    if common["is_common"]:
        warnings.append(common["reason"])
        tips.append("Choose a completely different password. Small edits to a common one are easy to guess.")
    for kind, (warning, tip) in PATTERN_TEXT.items():
        # A long multi-word passphrase is fine, so do not warn about its words
        if kind in kinds and not (kind == "word" and score >= 60):
            warnings.append(warning)
            tips.append(tip)
    if length < 15:
        tips.append("Make it at least 15 characters. Length is the most effective improvement.")
    if classes < 3 and length < 20:
        tips.append("Mix in other character types, or make the password much longer.")
    tips.append("Use a different password for every account and store them in a password manager.")
    tips.append("Turn on multi-factor authentication (MFA) wherever it is offered.")

    return {
        "score": score, "rating": rating, "color": color, "length": length,
        "characters": info, "character_types": classes,
        "entropy_bits": round(bits, 1), "is_common": common["is_common"],
        "complexity": complexity, "nist": nist, "warnings": warnings,
        "recommendations": tips, "crack_times": crack_times(bits),
    }
