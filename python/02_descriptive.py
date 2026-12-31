"""Descriptive results: follow-up, extraction rates, Table 1 and examiner agreement.

Usage: python python/02_descriptive.py
Reads output/analysis_dataset.csv; writes output/cohort_summary.csv, output/table1.csv,
output/extraction_by_group.csv and output/examiner_agreement.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("output")
ENTRY = 12  # months after surgery from which time at risk is counted


def cohort_summary(d: pd.DataFrame) -> pd.DataFrame:
    t, e = d["months"].astype(float), d["extracted"]
    per_patient = d.groupby("patient_id").size()
    patients = d.drop_duplicates("patient_id")
    at_risk = (t - ENTRY).sum()
    early = (t.clip(upper=60) - ENTRY).sum()
    late = (t - 60).clip(lower=0).sum()
    rows = {
        "teeth": len(d), "patients": len(patients), "extractions": e.sum(), "extracted_pct": 100 * e.mean(),
        "followup_median": t.median(), "followup_q1": t.quantile(.25), "followup_q3": t.quantile(.75),
        "followup_min": t.min(), "followup_max": t.max(),
        "tooth_years_at_risk": at_risk / 12, "rate_per_1000_tooth_months": 1000 * e.sum() / at_risk,
        "rate_12_to_60_months": 1000 * e[t <= 60].sum() / early, "rate_after_60_months": 1000 * e[t > 60].sum() / late,
        "extractions_after_60_months": e[t > 60].sum(),
        "teeth_per_patient_mean": per_patient.mean(), "teeth_per_patient_min": per_patient.min(),
        "teeth_per_patient_max": per_patient.max(),
        "xenograft_teeth": (d["xenograft"] == 1).sum(),
        "xenograft_and_autogenous_teeth": ((d["xenograft"] == 1) & (d["autogenous_bone"] == 1)).sum(),
        "stage_III_patients": (patients["stage"] == 3).sum(), "stage_IV_patients": (patients["stage"] == 4).sum(),
    }
    for g, name in [(1, "recall_4_months_or_less"), (2, "recall_6_months"), (3, "recall_9_months_or_more")]:
        rows[f"{name}_patients"] = (patients["recall_group"] == g).sum()
    for reason in ["periodontal", "root_fracture", "undetermined"]:
        rows[f"extractions_{reason}"] = ((e == 1) & (d["extraction_reason"] == reason)).sum()
    return pd.DataFrame({"measure": rows.keys(), "value": [round(float(v), 4) for v in rows.values()]})


def table1(d: pd.DataFrame) -> pd.DataFrame:
    groups = {"total": d, "retained": d[d["extracted"] == 0], "extracted": d[d["extracted"] == 1]}
    rows = []
    for label, col in [("Age, years", "age"), ("Initial probing depth, mm", "probing_depth_mm")]:
        rows.append({"variable": label, "level": "mean (SD)",
                     **{g: f"{x[col].mean():.1f} ({x[col].std():.1f})" for g, x in groups.items()}})
    categorical = [
        ("Sex", "female", {0: "Male", 1: "Female"}),
        ("Initial probing depth group", "pd_group", {1: "4-6 mm", 2: "7-9 mm", 3: ">=10 mm"}),
        ("Tooth type", "molar", {0: "Non-molar", 1: "Molar"}),
        ("Tooth position", "position", {1: "Anterior", 2: "Premolar", 3: "Molar"}),
        ("Smoking", "smoking", {0: "Not currently smoking", 1: "Currently smoking"}),
        ("Diabetes mellitus", "diabetes", {0: "No", 1: "Yes"}),
        ("Hypertension", "hypertension", {0: "No", 1: "Yes"}),
        ("Periodontitis stage", "stage", {3: "Stage III", 4: "Stage IV"}),
        ("Supportive periodontal care interval", "recall_group", {1: "<=4 months", 2: "6 months", 3: ">=9 months"}),
        ("Radiographic furcation involvement, molars", "fi_group_both", {1: "Absent", 2: "Present"}),
    ]
    for label, col, levels in categorical:
        for value, name in levels.items():
            row = {"variable": label, "level": name}
            for g, x in groups.items():
                base = x[x["molar"] == 1] if col.startswith("fi_") else x
                n = int((base[col] == value).sum())
                row[g] = f"{n} ({100 * n / len(base):.1f})"
            rows.append(row)
    return pd.DataFrame(rows)


def extraction_by_group(d: pd.DataFrame) -> pd.DataFrame:
    """Teeth, retained teeth and extracted teeth in each category, with percentages of the category."""
    fi = {0: "Non-molar", 1: "Molar without FI", 2: "Molar with FI"}
    groupings = [
        ("probing_depth", "pd_group", {1: "4-6 mm", 2: "7-9 mm", 3: ">=10 mm"}),
        ("tooth_type", "molar", {0: "Non-molar", 1: "Molar"}),
        ("tooth_position", "position", {1: "Anterior", 2: "Premolar", 3: "Molar"}),
        ("furcation", "fi_group_both", fi),
        ("furcation_either", "fi_group_either", fi),
        ("furcation_consensus", "fi_group_consensus", fi),
    ]
    rows = []
    for grouping, col, levels in groupings:
        for value, name in levels.items():
            x = d[d[col] == value]
            n, e = len(x), int(x["extracted"].sum())
            rows.append({"grouping": grouping, "group": name, "teeth": n, "retained": n - e,
                         "retained_pct": round(100 * (n - e) / n, 4) if n else np.nan,
                         "extracted": e, "extracted_pct": round(100 * e / n, 4) if n else np.nan})
    return pd.DataFrame(rows)


def agreement(d: pd.DataFrame) -> pd.DataFrame:
    """Percentage agreement and Cohen's kappa with the asymptotic standard error of
    Fleiss, Cohen and Everitt (1969)."""
    m = d[d["molar"] == 1]
    a, b = m["fi_examiner1"].astype(int), m["fi_examiner2"].astype(int)
    n = len(m)
    p = pd.crosstab(a, b).reindex(index=[0, 1], columns=[0, 1], fill_value=0).to_numpy() / n
    row, col = p.sum(1), p.sum(0)
    po, pe = np.trace(p), row @ col
    k = (po - pe) / (1 - pe)
    t1 = sum(p[i, i] * (1 - (row[i] + col[i]) * (1 - k)) ** 2 for i in range(2))
    t2 = (1 - k) ** 2 * sum(p[i, j] * (col[i] + row[j]) ** 2 for i in range(2) for j in range(2) if i != j)
    se = np.sqrt((t1 + t2 - (k - pe * (1 - k)) ** 2) / (n * (1 - pe) ** 2))
    return pd.DataFrame([{"molars": n, "maxillary_molars": int(m["maxillary"].sum()),
                          "mandibular_molars": int((m["maxillary"] == 0).sum()),
                          "agreed": int((a == b).sum()), "agreement_pct": round(100 * po, 1),
                          "kappa": round(k, 3), "lower_95": round(k - 1.96 * se, 3), "upper_95": round(k + 1.96 * se, 3)}])


def main() -> None:
    d = pd.read_csv(OUT / "analysis_dataset.csv")
    for name, table in [("cohort_summary", cohort_summary(d)), ("table1", table1(d)),
                        ("extraction_by_group", extraction_by_group(d)), ("examiner_agreement", agreement(d))]:
        table.to_csv(OUT / f"{name}.csv", index=False)
        print(f"\n{name}\n{table.to_string(index=False)}")


if __name__ == "__main__":
    main()
