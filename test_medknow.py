"""Quick checks.  Run:  python -m pytest"""
import pandas as pd
import pytest

from medknow.answer import URDU, make_report
from medknow.brain import MedKnow
from medknow.text_tools import LISTS, clean_name, to_english


@pytest.fixture(scope="module")
def medknow():
    return MedKnow()


def names(answer):
    return [medicine["name"] for medicine in answer["choices"]]


def test_clean_name():
    assert clean_name("Augmentin 625 Duo Tablet") == "augmentin duo"
    assert clean_name("Aziderm 10% Gel") == "aziderm"


def test_urdu_to_english():
    assert to_english("bukhar ki dawai") == "fever medicine"
    assert to_english("بخار کی دوا") == "fever medicine"


@pytest.mark.parametrize("text", ["Panadol", "panadol 500mg tablet", "پیناڈول"])
def test_exact_name_is_shown(medknow, text):
    assert medknow.ask(text)["medicine"]["name"] == "Panadol"


@pytest.mark.parametrize("text, name", [("agmentin", "Augmentin"), ("brofen", "Brufen"), ("panadol cf", "Panadol")])
def test_close_name_asks_first(medknow, text, name):
    answer = medknow.ask(text)
    assert answer["kind"] == "did_you_mean" and names(answer)[0] == name


def test_description_gives_a_group(medknow):
    assert medknow.ask("sugar ki dawai")["group"] == "diabetes"
    assert names(medknow.ask("dast ki dawai")) == ["Imodium"]   # and not the constipation medicine


@pytest.mark.parametrize("text", ["", "12345", "asdfgh"])
def test_never_guesses(medknow, text):
    assert medknow.ask(text)["kind"] == "not_sure"


def test_emergency(medknow):
    assert medknow.ask("seene mein dard hai")["kind"] == "emergency"


def test_urdu_report(medknow):
    report = make_report(medknow.ask("Panadol")["medicine"], "ur")
    assert report["uses"][0] == "بخار" and not report["checked"]


def test_every_fact_has_urdu():
    facts = pd.read_csv(LISTS / "ingredients.csv")
    for column in ["uses", "side_effects", "warnings"]:
        for text in facts[column]:
            assert all(phrase in URDU for phrase in text.split(";"))


def test_every_brand_has_facts():
    facts, brands = pd.read_csv(LISTS / "ingredients.csv"), pd.read_csv(LISTS / "brands.csv")
    assert set(brands["ingredients"]) <= set(facts["ingredients"])
