"""Write the answer in English and Urdu from ready sentences. No AI writes any text here."""
import pandas as pd

from medknow.text_tools import LISTS

NOTE = {
    "en": "This is for information only. Please ask a doctor or pharmacist.",
    "ur": "یہ صرف معلومات کے لیے ہے۔ براہ کرم ڈاکٹر یا فارماسسٹ سے پوچھیں۔",
}

phrases = pd.read_csv(LISTS / "phrases.csv")
URDU = dict(zip(phrases["english"], phrases["urdu"]))


def split(text):
    return text.split(";") if text else []


def make_report(medicine, language="en"):
    """Turn one medicine from the database into the parts that the app shows."""
    parts = {part: split(medicine[part]) for part in ["uses", "side_effects", "warnings", "others"]}
    name, ingredients = medicine["name"], medicine["ingredients"]

    # The Kaggle medicines are only in English, because nobody has checked them
    if language == "ur" and medicine["ours"]:
        for part in ["uses", "side_effects", "warnings"]:
            parts[part] = [URDU[text] for text in parts[part]]
        name = medicine["brand_urdu"] or name
        summary = f"{name} میں {ingredients} ہوتا ہے۔ یہ عام طور پر ان کے لیے استعمال ہوتی ہے: {'، '.join(parts['uses'])}۔"
    else:
        uses = [text.removeprefix("Treatment of ") for text in parts["uses"]]
        summary = f"{name} contains {ingredients}. " if ingredients else f"{name}. "
        summary += f"It is generally used for: {', '.join(uses)}."

    return {
        "name": name, "summary": summary, **parts, "group": medicine["group"], "source": medicine["source"],
        "checked": bool(medicine["checked_by"]), "ours": bool(medicine["ours"]), "note": NOTE[language],
    }
