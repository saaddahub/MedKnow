"""Draw practice medicine boxes and read them with EasyOCR, to get training lines for Model 3.

We use this until we have our own photos.  Run:  python -m medknow.practice_boxes 120
"""
import random
import sys

import pandas as pd
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from rapidfuzz import fuzz

from medknow.database import ROOT
from medknow.photo_model import read_lines
from medknow.text_tools import LISTS

FOLDER = ROOT / "data" / "practice_boxes"
OTHER_LINES = [
    "30 Tablets", "10 x 10 Capsules", "20 Film Coated Tablets", "Batch No. B{n}", "Mfg. Date 0{d}/2026", "Exp. Date 0{d}/2028",
    "Store below 25 C", "Protect from light and moisture", "Keep out of the reach of children", "Rx only",
    "To be sold on prescription only", "For oral use", "M.R.P. Rs. {n}", "Reg. No. 0{n}", "Dosage: as directed by the physician",
    "Shake well before use", "Net content 60 ml",
]
FONTS = ["arial.ttf", "arialbd.ttf", "times.ttf", "verdana.ttf", "calibrib.ttf", "georgiab.ttf"]


def load_font(size):
    try:
        return ImageFont.truetype(random.choice(FONTS), size)
    except OSError:   # these fonts only come with Windows
        return ImageFont.load_default(size)


def box_text(medicine):
    """What is written on the box: a list of (text, label, size)."""
    name = medicine["name"]
    if random.random() < 0.5:   # half of the boxes show only the brand word, half show "Azithral 500 Tablet"
        name = name.split()[0]
    lines = [(name.upper() if random.random() < 0.5 else name, "name", random.randint(44, 90))]
    for part in ["short_composition1", "short_composition2"]:
        if isinstance(medicine[part], str):
            lines.append((" ".join(medicine[part].replace("(", " ").replace(")", "").split()), "ingredient", random.randint(22, 48)))
    others = random.sample(OTHER_LINES, random.randint(3, 6))
    lines += [(t.format(n=random.randint(1000, 99999), d=random.randint(1, 9)), "other", random.randint(16, 40)) for t in others]
    company = (medicine["manufacturer_name"], "company", random.randint(18, 40))
    if random.random() < 0.3:
        random.shuffle(lines)   # some boxes have the name in the middle or at the bottom
    lines.insert(random.choice([0, len(lines), len(lines)]), company)
    return lines


def draw_box(lines, file):
    paper = tuple(random.randint(200, 255) for _ in range(3))
    image = Image.new("RGB", (900, 90 + sum(size + 26 for *_, size in lines)), paper)
    draw = ImageDraw.Draw(image)
    y = 40
    for text, _, size in lines:
        font = load_font(size)
        while draw.textlength(text, font) > 820 and size > 14:   # make long text fit
            size -= 2
            font = load_font(size)
        ink = tuple(random.randint(0, 110) for _ in range(3))
        draw.text((random.randint(30, max(31, 860 - int(draw.textlength(text, font)))), y), text, ink, font)
        y += size + 26
    image = image.rotate(random.uniform(-4, 4), expand=True, fillcolor=(90, 90, 90))   # like a photo that is not straight
    image.filter(ImageFilter.GaussianBlur(random.uniform(0, 1.3))).save(file, quality=random.randint(45, 90))


def label_lines(found, lines):
    """EasyOCR makes reading mistakes, so give each line the label of the most similar text we drew."""
    labels = []
    for text in found["text"]:
        best = max(lines, key=lambda line: fuzz.partial_ratio(text.lower(), line[0].lower()) + fuzz.ratio(text.lower(), line[0].lower()))
        labels.append(best[1])
    return found.assign(label=labels)


def main(how_many, seed=0):
    random.seed(seed)
    FOLDER.mkdir(exist_ok=True)
    medicines = pd.read_csv(ROOT / "data" / "A_Z_medicines_dataset_of_India.csv").sample(how_many, random_state=seed)
    tables = []
    for number, (_, medicine) in enumerate(medicines.iterrows()):
        lines, file = box_text(medicine), FOLDER / f"practice_{seed}_{number}.jpg"
        draw_box(lines, file)
        tables.append(label_lines(read_lines(file), lines).assign(photo=file.stem))
    return pd.concat(tables)[["photo", "text", "height", "position", "label"]].round(4)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 120).to_csv(LISTS / "box_lines.csv", index=False)
    print("Saved lists/box_lines.csv")
