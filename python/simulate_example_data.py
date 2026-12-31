"""Write data/simulated_example.csv, an artificial data set for testing the code.

Every value is drawn at random from arbitrary distributions. No patient record was used,
and results obtained with this file have no clinical meaning.

Usage: python python/simulate_example_data.py
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(1)
FDI = [q * 10 + u for q in (1, 2, 3, 4) for u in range(1, 8)]
rows = []
for i in range(1, 161):
    patient = {
        "patient_id": f"SIM{i:03d}", "age": int(np.clip(rng.normal(60, 10), 25, 85)),
        "sex": rng.choice(["male", "female"]), "smoking": int(rng.random() < .15),
        "diabetes": int(rng.random() < .15), "hypertension": int(rng.random() < .3),
        "stage": int(rng.choice([3, 4], p=[.9, .1])), "recall_months": int(rng.choice([3, 4, 6, 9, 12], p=[.2, .1, .5, .1, .1])),
    }
    for tooth in rng.choice(FDI, size=rng.integers(1, 4), replace=False):
        molar = tooth % 10 >= 6
        truth = rng.random() < .5
        fi = [int(rng.random() < (.85 if truth else .15)) if molar else np.nan for _ in range(3)]
        depth = int(rng.integers(4, 14))
        hazard = .004 * np.exp(.12 * (depth - 8) + (.8 if molar and truth else 0))
        event_time, censor_time = 12 + rng.exponential(1 / hazard), rng.integers(12, 170)
        extracted = int(event_time <= censor_time)
        rows.append({
            **patient, "tooth_no": int(tooth), "extracted": extracted, "months": int(min(event_time, censor_time)),
            "probing_depth_mm": depth, "xenograft": 1, "autogenous_bone": int(rng.random() < .05),
            "membrane": int(rng.random() < .96),
            "extraction_reason": rng.choice(["periodontal", "root_fracture", "undetermined"], p=[.8, .15, .05]) if extracted else "",
            "fi_examiner1": fi[0], "fi_examiner2": fi[1], "fi_consensus": fi[2],
        })
pd.DataFrame(rows).to_csv("data/simulated_example.csv", index=False)
print(f"written data/simulated_example.csv: {len(rows)} simulated teeth")
