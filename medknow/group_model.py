"""Model 2: logistic regression. Reads a description and predicts the medicine group.

Train once:  python -m medknow.group_model
"""
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline, make_union

from medknow.database import GROUPS, ROOT
from medknow.text_tools import LISTS, to_english

MODEL_FILE = ROOT / "data" / "group_model.joblib"


def load_kaggle_texts():
    """Each different "uses" text once, with its most common group.

    The file repeats the same texts thousands of times. We remove the repeats BEFORE splitting,
    or the model would be tested on texts it has already seen (data leakage).
    """
    df = pd.read_csv(ROOT / "data" / "medicine_dataset.csv", low_memory=False)
    uses = df[[f"use{i}" for i in range(5)]].fillna("")
    df["text"] = [" ".join(x for x in row if x).lower() for row in uses.values]
    df["group"] = df["Therapeutic Class"].map(GROUPS)
    df = df.dropna(subset="group")
    return df.groupby("text")["group"].agg(lambda groups: groups.mode()[0]).reset_index()


def load_sentences(file):
    df = pd.read_csv(LISTS / file)
    return pd.DataFrame({"text": df["sentence"].map(to_english), "group": df["group"]})


def split_data():
    """85% of the Kaggle texts + our own sentences for training. The other 15% is only for the final test."""
    train, test = train_test_split(load_kaggle_texts(), test_size=0.15, random_state=0)
    train = pd.concat([train, load_sentences("training_sentences.csv")], ignore_index=True)
    return train, test


def make_model(classifier):
    """Text -> TF-IDF numbers (whole words + pieces of words) -> classifier."""
    features = make_union(
        TfidfVectorizer(ngram_range=(1, 2)),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)),
    )
    return make_pipeline(features, classifier)


def train():
    data, _ = split_data()
    model = make_model(LogisticRegression(max_iter=1000, alpha=0.1, class_weight="balanced"))
    model.fit(data["text"], data["group"])
    joblib.dump(model, MODEL_FILE)
    return model


def predict_group(model, text):
    """Returns the best group and how sure the model is (0 to 1)."""
    chances = model.predict_proba([to_english(text)])[0]
    best = chances.argmax()
    return model.classes_[best], chances[best]


if __name__ == "__main__":
    train()
    print("Saved", MODEL_FILE.name)
