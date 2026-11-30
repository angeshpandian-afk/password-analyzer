"""Common-password detection against a local, offline blocklist."""
import re

from .wordlist import DATA

LEET = str.maketrans({"@": "a", "4": "a", "3": "e", "1": "i", "!": "i",
                      "0": "o", "5": "s", "$": "s", "7": "t"})


def _load():
    lines = (DATA / "common_passwords.txt").read_text(encoding="utf-8").splitlines()
    return frozenset(x.strip().lower() for x in lines if x.strip() and not x.startswith("#"))


COMMON = _load()


def deleet(text):
    return text.translate(LEET)


def check_common(password):
    low = password.lower()
    if low in COMMON:
        return {"is_common": True, "match": "exact",
                "reason": "This is on the list of commonly used passwords."}
    # Disguises: leetspeak, plus digits or symbols added at either end
    trimmed = re.sub(r"^[\d\W_]+|[\d\W_]+$", "", low)
    variants = {deleet(low), trimmed, deleet(trimmed),
                re.sub(r"[\d\W_]+$", "", deleet(low))}
    if any(len(v) >= 4 and v in COMMON for v in variants):
        return {"is_common": True, "match": "variant",
                "reason": "This is a simple variation of a common password or word."}
    return {"is_common": False, "match": None, "reason": ""}
