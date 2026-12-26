"""Run this once after you download the data. It builds the database and trains the models."""
import sys

from medknow import database, group_model, photo_model

for file in ["medicine_dataset.csv", "A_Z_medicines_dataset_of_India.csv"]:
    if not (database.ROOT / "data" / file).exists():
        sys.exit(f"Missing: data/{file}. The README says where to download it.")

print("Medicines saved:", database.build())
group_model.train()
print("Model 2 trained: medicine group")
photo_model.train()
print("Model 3 trained: name on a box photo")
print("Ready. Now run:  streamlit run app.py")
