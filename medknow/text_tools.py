"""Clean medicine names, and change Urdu and Roman Urdu words to English."""
import re
import unicodedata
from pathlib import Path

import pandas as pd

LISTS = Path(__file__).parent.parent / "lists"

FORM_WORDS = {
    "tablet", "tablets", "capsule", "capsules", "syrup", "injection", "cream", "gel",
    "drops", "drop", "suspension", "ointment", "lotion", "solution", "eye", "ear", "oral",
    "powder", "infusion", "soap", "shampoo", "spray", "respules", "inhaler", "rotacaps", "dry",
    "sr", "er", "xr", "cr", "md", "dt", "mr", "od", "forte",
}


def clean_name(text):
    """Augmentin 625 Duo Tablet -> augmentin duo"""
    text = text.lower()
    text = re.sub(r"\d[\d./%]*\s*((mg|ml|mcg|gm|g|iu|w/w|w/v)\b|%)?(/\S+)?", " ", text)  # strength
    text = re.sub(r"[^a-z\s-]", " ", text)                                               # symbols
    words = [word for word in text.split() if word not in FORM_WORDS]
    return " ".join(words)


def load_dictionary():
    """Every Urdu or Roman Urdu word we know, with its English meaning. Longest first."""
    words = pd.read_csv(LISTS / "urdu_words.csv", keep_default_na=False)   # some words have no meaning we need
    brands = pd.read_csv(LISTS / "brands.csv")
    pairs = list(zip(words["word"], words["english"])) + list(zip(brands["brand_urdu"], brands["brand"]))
    return sorted(pairs, key=lambda pair: len(pair[0]), reverse=True)


DICTIONARY = load_dictionary()


def to_english(text):
    """bukhar ki dawai -> fever medicine"""
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.replace("ي", "ی").replace("ك", "ک")   # Arabic keyboards type these two letters differently
    for word, english in DICTIONARY:
        text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", f" {english.lower()} ", text)
    return " ".join(text.split())
