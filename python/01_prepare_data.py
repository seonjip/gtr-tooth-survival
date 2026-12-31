"""Derive the analysis variables from the de-identified tooth-level table.

Usage: python python/01_prepare_data.py data/gtr_teeth.csv
Writes output/analysis_dataset.csv (one row per tooth in the cohort) and
output/cohort_flow.csv (numbers of teeth and patients before and after the membrane criterion).
Input columns are described in data/README.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("output")
MIN_FOLLOWUP_MONTHS = 12
REQUIRED = [
    "patient_id", "tooth_no", "extracted", "months", "age", "sex", "smoking", "diabetes",
    "hypertension", "probing_depth_mm", "xenograft", "autogenous_bone", "membrane",
    "extraction_reason", "fi_examiner1", "fi_examiner2", "fi_consensus", "stage", "recall_months",
]


def derive(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    # initial probing depth: 1 = 4-6 mm, 2 = 7-9 mm, 3 = 10 mm or greater
    d["pd_group"] = pd.cut(d["probing_depth_mm"], [-np.inf, 6, 9, np.inf], labels=[1, 2, 3]).astype(int)
    # tooth position from the second digit of the FDI number: 1 = anterior, 2 = premolar, 3 = molar
    unit = d["tooth_no"] % 10
    d["position"] = np.where(unit <= 3, 1, np.where(unit <= 5, 2, 3))
    d["molar"] = (d["position"] == 3).astype(int)
    d["maxillary"] = (d["tooth_no"] < 30).astype(int)
    d["female"] = (d["sex"] == "female").astype(int)
    d["extracted_periodontal"] = ((d["extracted"] == 1) & (d["extraction_reason"] == "periodontal")).astype(int)
    # recall interval: 1 = 4 months or less, 2 = 6 months, 3 = 9 months or more
    d["recall_group"] = np.select([d["recall_months"] <= 4, d["recall_months"] <= 6], [1, 2], default=3)
    # radiographic furcation involvement (FI) of molars under each definition:
    # 0 = non-molar, 1 = molar without FI, 2 = molar with FI. "both" is the primary definition.
    e1, e2 = d["fi_examiner1"], d["fi_examiner2"]
    definitions = {
        "both": (e1 == 1) & (e2 == 1),
        "either": (e1 == 1) | (e2 == 1),
        "consensus": d["fi_consensus"] == 1,
    }
    for name, present in definitions.items():
        d[f"fi_group_{name}"] = np.where(d["molar"] == 0, 0, 1 + present.astype(int))
    return d


def check(d: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED if c not in d.columns]
    if missing:
        raise SystemExit(f"missing columns: {missing}")
    if d.duplicated(["patient_id", "tooth_no"]).any():
        raise SystemExit("duplicate patient-tooth records")
    if (d["months"] < MIN_FOLLOWUP_MONTHS).any():
        raise SystemExit("a record has less than 12 months of follow-up")
    molars = (d["membrane"] == 1) & (d["tooth_no"] % 10 >= 6)  # teeth without a membrane were not read
    if d.loc[molars, ["fi_examiner1", "fi_examiner2", "fi_consensus"]].isna().any().any():
        raise SystemExit("a molar in the cohort has no furcation reading")


def main() -> None:
    raw = pd.read_csv(sys.argv[1])
    check(raw)
    cohort = derive(raw[raw["membrane"] == 1])  # GTR is defined by placement of a barrier membrane
    OUT.mkdir(exist_ok=True)
    cohort.to_csv(OUT / "analysis_dataset.csv", index=False)
    flow = {"eligible_teeth": len(raw), "eligible_patients": raw["patient_id"].nunique(),
            "teeth_without_membrane": int((raw["membrane"] == 0).sum()),
            "analyzed_teeth": len(cohort), "analyzed_patients": cohort["patient_id"].nunique()}
    pd.DataFrame({"measure": flow.keys(), "value": flow.values()}).to_csv(OUT / "cohort_flow.csv", index=False)
    print(f"eligible: {len(raw)} teeth in {raw['patient_id'].nunique()} patients")
    print(f"without a membrane, excluded: {int((raw['membrane'] == 0).sum())} teeth")
    print(f"analyzed: {len(cohort)} teeth in {cohort['patient_id'].nunique()} patients, "
          f"{int(cohort['extracted'].sum())} extractions")


if __name__ == "__main__":
    main()
