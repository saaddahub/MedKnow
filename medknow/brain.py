"""Join the models. This is what the web page and the WhatsApp bot use.

ask() always returns one of these:
  {"kind": "medicine", "medicine": ...}               we are sure
  {"kind": "did_you_mean", "choices": [...]}          a name is close, so the user must choose
  {"kind": "group", "group": ..., "choices": [...]}   the text is a description
  {"kind": "emergency"}                               the text sounds like an emergency
  {"kind": "not_sure"}                                we never guess
"""
import joblib
import pandas as pd

from medknow import database, group_model, photo_model
from medknow.name_search import NameSearch
from medknow.text_tools import LISTS, clean_name, to_english

CLOSE_NAME = 0.7    # below this, the name is too different to suggest
EMERGENCY = ["chest pain", "heart attack", "cannot breathe", "overdose", "poison", "suicide"]
SURE_GROUP = 0.4    # chosen in notebooks/02_medicine_group.ipynb


class MedKnow:
    def __init__(self):
        all_names, our_names = database.all_names()
        self.name_search = NameSearch(all_names, our_names)
        self.our_names = set(our_names)
        self.group_model = joblib.load(group_model.MODEL_FILE)
        self.photo_model = joblib.load(photo_model.MODEL_FILE)
        # Words like "fever" and "medicine" show that the text is a description, not a name
        sentences = pd.read_csv(LISTS / "training_sentences.csv")["sentence"]
        self.description_words = {word for sentence in sentences for word in sentence.split() if len(word) > 3}

    def ask(self, text):
        english = to_english(text)
        if any(words in english for words in EMERGENCY):
            return {"kind": "emergency"}
        name = clean_name(english)
        if name in self.our_names:
            return {"kind": "medicine", "medicine": database.get_medicine(name)}

        # One of our names with extra words, like "side effects of brufen". We ask, because
        # "Panadol CF" is not the same medicine as "Panadol".
        inside = [n for n in self.our_names if f" {n} " in f" {name} "]
        if inside:
            return {"kind": "did_you_mean", "choices": [database.get_medicine(max(inside, key=len))]}

        matches = self.name_search.search(english)
        our_match = matches and matches[0][0] in self.our_names and matches[0][1] >= CLOSE_NAME
        if not our_match and self.description_words & set(name.split()):
            return self.ask_group(english)
        if matches and matches[0][1] == 1:
            return {"kind": "medicine", "medicine": database.get_medicine(matches[0][0])}

        close = [database.get_medicine(found) for found, score in matches if score >= CLOSE_NAME]
        if close:
            return {"kind": "did_you_mean", "choices": close}
        return self.ask_group(english)

    def ask_group(self, english):
        group, chance = group_model.predict_group(self.group_model, english)
        if chance < SURE_GROUP:
            return {"kind": "not_sure"}
        brands = database.our_brands_in_group(group)
        # "diarrhoea medicine" must not list a constipation medicine, so keep the brands with that use
        words = [word for word in english.split() if len(word) > 3 and word != "medicine"]
        matching = [brand for brand in brands if any(word in brand["uses"] for word in words)]
        return {"kind": "group", "group": group, "chance": chance, "choices": matching or brands}

    def ask_photo(self, photo):
        """Returns the line that we read as the name, and the answer for it."""
        name = photo_model.find_name(self.photo_model, photo_model.read_lines(photo))
        return name, self.ask(name) if name else {"kind": "not_sure"}
