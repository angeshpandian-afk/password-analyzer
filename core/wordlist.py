"""Loads the word list used for passphrases and dictionary-word detection."""
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
WORD_LIST = (DATA / "wordlist.txt").read_text(encoding="utf-8").split()
WORDS = frozenset(WORD_LIST)
