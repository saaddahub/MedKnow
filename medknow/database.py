"""Build medicines.db (one SQLite file) and read medicines from it.

Run once:  python -m medknow.database
"""
import re
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from medknow.text_tools import LISTS, clean_name

ROOT = Path(__file__).parent.parent
DB_FILE = ROOT / "data" / "medicines.db"
KAGGLE = "Kaggle, 250k Medicines (not an official source)"

# The Kaggle classes, merged into our 16 groups
GROUPS = {
    "PAIN ANALGESICS": "pain and fever", "ANTI INFECTIVES": "infection", "ANTI MALARIALS": "infection",
    "GASTRO INTESTINAL": "stomach", "NEURO CNS": "brain and nerves", "RESPIRATORY": "breathing and allergy",
    "CARDIAC": "heart and blood pressure", "ANTI DIABETIC": "diabetes", "OPHTHAL": "eye and ear",
    "OTOLOGICALS": "eye and ear", "OPHTHAL OTOLOGICALS": "eye and ear", "DERMA": "skin",
    "HORMONES": "hormones", "GYNAECOLOGICAL": "women's health", "VITAMINS MINERALS NUTRIENTS": "vitamins",
    "ANTI NEOPLASTICS": "cancer", "BLOOD RELATED": "blood", "UROLOGY": "urine and kidney",
    "SEX STIMULANTS REJUVENATORS": "urine and kidney", "VACCINES": "vaccines",
}


def our_medicines():
    """Our own list: each brand gets the facts of its ingredients. Each ingredient is also a medicine."""
    facts = pd.read_csv(LISTS / "ingredients.csv", keep_default_na=False)
    brands = pd.read_csv(LISTS / "brands.csv", keep_default_na=False)
    brands = brands.rename(columns={"brand": "name"}).merge(facts, on="ingredients")
    single = facts.assign(name=facts["ingredients"].map(lambda x: x[0].upper() + x[1:]))
    ours = pd.concat([brands, single]).drop_duplicates("name")
    # "others" = our brands with the same ingredients
    same = brands.groupby("ingredients")["name"].apply(list)
    ours["others"] = [";".join(n for n in same[i] if n != name) for i, name in zip(ours["ingredients"], ours["name"])]
    ours["ours"] = 1
    return ours


def kaggle_medicines():
    """The two Kaggle files joined by name."""
    df = pd.read_csv(ROOT / "data" / "medicine_dataset.csv", low_memory=False)
    az = pd.read_csv(ROOT / "data" / "A_Z_medicines_dataset_of_India.csv")

    def join(prefix, count):   # use0, use1, ... -> "text;text"
        columns = [f"{prefix}{i}" for i in range(count)]
        return [";".join(x for x in row if isinstance(x, str)) for row in df[columns].values]

    def names_only(text):   # "Azithral 500 Tablet;Azithral 250 Tablet" -> "Azithral"
        return ";".join(dict.fromkeys(clean_name(x).title() for x in text.split(";") if clean_name(x)))

    az["name"] = az["name"].str.lower()
    # Many strengths share one cleaned name, so we leave the strength "(500mg)" out
    parts = az[["short_composition1", "short_composition2"]].fillna("")
    az["ingredients"] = [" + ".join(re.sub(r"\(.*?\)", "", x).strip() for x in row if x) for row in parts.values]
    ingredients = az.drop_duplicates("name").set_index("name")["ingredients"]
    return pd.DataFrame({
        "name": df["name"].map(clean_name).str.title(), "ingredients": df["name"].map(ingredients).fillna(""),
        "group": df["Therapeutic Class"].map(GROUPS).fillna(""),
        "uses": join("use", 5), "side_effects": join("sideEffect", 6), "warnings": "",
        "others": [names_only(x) for x in join("substitute", 5)], "source": KAGGLE, "checked_by": "", "ours": 0,
    }).drop_duplicates("name")


def build():
    table = pd.concat([our_medicines(), kaggle_medicines()])
    table["clean"] = table["name"].map(clean_name)
    table = table[table["clean"].str.len() > 2].drop_duplicates("clean")   # ours come first, so ours are kept
    with closing(sqlite3.connect(DB_FILE)) as db:
        table.to_sql("medicines", db, if_exists="replace", index=False)
        db.execute("CREATE INDEX by_clean ON medicines (clean)")
        db.commit()
    return len(table)


def read(sql, values=()):
    with closing(sqlite3.connect(DB_FILE)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(sql, values)]


def get_medicine(clean):
    rows = read("SELECT * FROM medicines WHERE clean = ?", (clean,))
    return rows[0] if rows else None


def all_names():
    """Two lists: every cleaned name, and the cleaned names on our own list."""
    rows = read("SELECT clean, ours FROM medicines")
    return [r["clean"] for r in rows], [r["clean"] for r in rows if r["ours"]]


def our_brands_in_group(group):
    """Our brands in one group. Names that are only an ingredient are left out."""
    return read('SELECT * FROM medicines WHERE ours = 1 AND "group" = ? AND brand_urdu IS NOT NULL ORDER BY name', (group,))


if __name__ == "__main__":
    print("Medicines saved:", build())
