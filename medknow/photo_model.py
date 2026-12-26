"""Model 3: random forest. Finds the medicine name among the lines of text on a box photo.

Train once:       python -m medknow.photo_model
Read your photos: python -m medknow.photo_model photos
"""
import sys
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.ensemble import RandomForestClassifier

from medknow.database import ROOT
from medknow.text_tools import LISTS

MODEL_FILE = ROOT / "data" / "photo_model.joblib"
FEATURES = ["length", "words", "digits", "capitals", "has_mg", "has_company_word", "size", "position"]


@lru_cache   # loading EasyOCR is slow, so we do it only once
def reader():
    import easyocr
    return easyocr.Reader(["en"], gpu=False, verbose=False)


def read_lines(photo):
    """EasyOCR reads the photo. We keep the text of each line, how tall it is and where it is (0 = top, 1 = bottom)."""
    image = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")   # turn phone photos the right way up
    image.thumbnail((1280, 1280))
    rows = []
    for corners, text, _ in reader().readtext(np.array(image)):
        ys = [y for _, y in corners]
        rows.append({"text": text, "height": (max(ys) - min(ys)) / image.height, "position": min(ys) / image.height})
    return pd.DataFrame(rows, columns=["text", "height", "position"])


def add_features(lines):
    """Turn each line of one photo into simple numbers."""
    text = lines["text"].astype(str)
    length = text.str.len().clip(lower=1)
    return lines.assign(
        length=length,
        words=text.str.split().str.len(),
        digits=text.str.count(r"\d") / length,
        capitals=text.str.count(r"[A-Z]") / length,
        has_mg=text.str.contains(r"\d\s*(?:mg|ml|mcg|iu|%)", case=False).astype(int),
        has_company_word=text.str.contains(r"pharma|ltd|limited|laborator|healthcare|private", case=False).astype(int),
        size=lines["height"] / lines["height"].max(),   # 1 = the biggest text on this box
    )


def load_box_lines():
    """The labelled lines, with features. Features are made box by box."""
    lines = pd.read_csv(LISTS / "box_lines.csv", keep_default_na=False)
    return pd.concat([add_features(box) for _, box in lines.groupby("photo")], ignore_index=True)


def train():
    lines = load_box_lines()
    model = RandomForestClassifier(n_estimators=200, random_state=0)
    model.fit(lines[FEATURES], lines["label"])
    joblib.dump(model, MODEL_FILE)
    return model


def find_name(model, lines):
    """The line that is most likely to be the medicine name, or "" if the photo has no text."""
    if lines.empty:
        return ""
    chances = model.predict_proba(add_features(lines)[FEATURES])
    name_chance = chances[:, list(model.classes_).index("name")]
    return lines["text"].iloc[name_chance.argmax()]


if __name__ == "__main__":
    if len(sys.argv) > 1:   # read our own photos, so we can fill in the "label" column by hand
        photos = [p for p in sorted(Path(sys.argv[1]).iterdir()) if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
        tables = [read_lines(p).assign(photo=p.stem, label="") for p in photos]
        pd.concat(tables)[["photo", "text", "height", "position", "label"]].to_csv("my_box_lines.csv", index=False)
        print("Saved my_box_lines.csv. Fill in the label column: name, ingredient, company or other.")
    else:
        train()
        print("Saved", MODEL_FILE.name)
