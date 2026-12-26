# MedKnow

MedKnow is a machine learning project. A user gives the name of a medicine, even badly spelled, or describes it in words. Our models work out which medicine is meant and show simple information about it in English and Urdu.

We train small, classic models with scikit-learn. There is no LLM.

## Models

| Model | Job | Status |
|---|---|---|
| 1. Name search (TF-IDF + edit distance) | Finds a medicine even when it is misspelled | First version: [notebook](notebooks/01_name_search.ipynb) |
| 2. Logistic regression | Predicts the medicine group from a description | To do |
| 3. Random Forest | Finds the medicine name in the text on a box photo | To do |

**First result for Model 1**, on 1,000 misspelled names searched against 162,530 names. The table shows how often the right name was in the top 3:

| Method | 1 mistake | 2 mistakes |
|---|---|---|
| TF-IDF only | 73% | 39% |
| TF-IDF + edit distance | 95% | 74% |

## Run it

1. Install the packages:

   ```
   pip install -r requirements.txt
   ```

2. Download the [250k Medicines dataset](https://www.kaggle.com/datasets/shudhanshusingh/250k-medicines-usage-side-effects-and-substitutes) from Kaggle, unzip it, and put `medicine_dataset.csv` in a folder called `data`. The file is about 89 MB, so it is not in this repository.

3. Open the notebook:

   ```
   jupyter notebook notebooks/01_name_search.ipynb
   ```

## Data

By Shudhanshu Singh on Kaggle, licence CC BY-SA 4.0. The medicines are Indian, so some common Pakistani names, such as Panadol, are missing. We will add our own list.

## Safety

This project is for learning and information only. It never suggests a dose or which medicine to take. Please ask a doctor or pharmacist.
