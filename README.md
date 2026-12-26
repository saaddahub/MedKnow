# MedKnow

MedKnow is a machine learning project. A user gives the name of a medicine, even badly spelled, or describes it in words. They can type, speak, or send a photo of the box. Our models work out which medicine is meant and show simple information about it in English and Urdu.

We train small, classic models with scikit-learn. There is no LLM. Every answer is put together from sentences in our own lists.

## Models

| Model | Job | Notebook |
|---|---|---|
| 1. Name search (TF-IDF + edit distance) | Finds a medicine even when it is misspelled | [01](notebooks/01_name_search.ipynb) |
| 2. Logistic regression | Predicts the medicine group from a description | [02](notebooks/02_medicine_group.ipynb) |
| 3. Random forest | Finds the medicine name in the text on a box photo | [03](notebooks/03_box_photo.ipynb) |

EasyOCR (photo to text) and Google's speech service (voice to text) are ready-made tools. We do not train them.

## Results so far

**Model 1**, on 1,000 misspelled names searched against 162,455 names. The table shows how often the right name was in the top 3:

| Method | 1 mistake | 2 mistakes |
|---|---|---|
| TF-IDF only | 74% | 38% |
| TF-IDF + edit distance | 94% | 71% |

**Model 2**, on medicines it never saw in training: 73% accuracy and 0.65 macro F1. Our goal was 0.75, so we have not reached it yet.

**Model 3**, on 30 test boxes: it found the name on all 30. The simple rule "take the biggest text" found 27. These are practice boxes that we drew ourselves, not real photos, so real photos will be harder.

## Set it up

You need Python 3.12 or newer. We tested it on 3.14.

1. Install the packages. This is a big download, because EasyOCR needs PyTorch:

   ```
   pip install -r requirements.txt
   ```

2. Download two datasets from Kaggle, unzip them, and put both files in a folder called `data`:

   - [250k Medicines](https://www.kaggle.com/datasets/shudhanshusingh/250k-medicines-usage-side-effects-and-substitutes): `medicine_dataset.csv`
   - [A-Z Medicine Dataset of India](https://www.kaggle.com/datasets/shudhanshusingh/az-medicine-dataset-of-india): `A_Z_medicines_dataset_of_India.csv`

3. Build the database and train the models. You do this once:

   ```
   python prepare.py
   ```

4. Open the web page:

   ```
   streamlit run app.py
   ```

The first photo takes longer, because EasyOCR downloads its reading model.

## Test it

```
python -m pytest
```

Then try these on the web page:

| Write this | You should see |
|---|---|
| Panadol | The medicine, in English and Urdu |
| agmentin | "Did you mean one of these?" with Augmentin first |
| bukhar ki dawai | The group "pain and fever" |
| seene mein dard | The emergency message |
| asdfgh | "We could not find this medicine" |

## WhatsApp bot

You need a free [Twilio](https://www.twilio.com) account and [ngrok](https://ngrok.com), which gives your computer a public address.

1. In Twilio, open the WhatsApp sandbox and join it from your phone.
2. Run `ngrok http 5000` and copy the https address.
3. In the sandbox settings, set "When a message comes in" to that address plus `/whatsapp`.
4. In a new PowerShell window, set these three values and start the bot. Never put the token in a file that you commit:

   ```
   $env:TWILIO_ACCOUNT_SID = "your account SID"
   $env:TWILIO_AUTH_TOKEN = "your auth token"
   $env:PUBLIC_URL = "your ngrok https address"
   python whatsapp_bot.py
   ```

## Files

| File | What it does |
|---|---|
| `app.py`, `style.css` | The web page |
| `whatsapp_bot.py` | The WhatsApp bot |
| `prepare.py` | Builds the database and trains the models |
| `medknow/brain.py` | Joins the models: takes a question, returns an answer |
| `medknow/name_search.py` | Model 1 |
| `medknow/group_model.py` | Model 2 |
| `medknow/photo_model.py` | Model 3 |
| `medknow/practice_boxes.py` | Draws the practice boxes for Model 3 |
| `medknow/text_tools.py` | Cleans names and turns Urdu words into English |
| `medknow/answer.py` | Writes the answer from ready sentences |
| `medknow/voice.py` | Voice to text |
| `medknow/database.py` | Builds and reads the SQLite database |
| `lists/` | Our own medicine facts, Urdu words and training sentences |

## Still to do

- **Check the facts.** No one has checked `lists/ingredients.csv` yet. Compare each row with its source, then write your name in `checked_by`. The vitamin B1 + B6 + B12 row (Neurobion) has no source yet, so find one first. Until then, the app shows "Not checked by our team yet".
- **Read the Urdu** in `lists/phrases.csv` and `lists/brands.csv`, and fix mistakes.
- **Confirm the brands.** 28 brands in `lists/brands.csv` have no DRAP registration number.
- **Take about 100 real box photos** and train Model 3 again. Notebook 3 says how.
- **Collect real questions** from other people. We wrote the practice sentences ourselves, so our Urdu score is not a fair test.

## Data

Both datasets are by Shudhanshu Singh on Kaggle, licence CC BY-SA 4.0. The medicines are Indian, so we added our own list of common Pakistani brands. Its sources are official US medicine labels, NHS pages, and the DRAP price list for registration numbers.

## Safety and privacy

This project is for learning and information only. It never suggests a dose or which medicine to take. Please ask a doctor or pharmacist.

We do not save photos, voice recordings or messages. Voice recordings are sent to Google to turn them into text. WhatsApp messages pass through Twilio.
