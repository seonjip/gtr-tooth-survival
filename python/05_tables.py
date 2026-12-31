"""Tables in the layout of the article: Tables 1 to 3 and Tables A to E of S1 File.

Usage: python python/05_tables.py
Run after python/02_descriptive.py and R/03_survival_analysis.R. Reads the result tables in
output/ and writes output/tables/Table1.csv, Table2.csv, Table3.csv, S1_TableA.csv to
S1_TableE.csv and S1_table_notes.csv (the numbers given in the notes below the tables of S1 File).
The files are UTF-8 with a byte order mark, so that spreadsheet programs show the symbols correctly.
"""
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

OUT = Path("output")
TABLES = OUT / "tables"
DASH, EM, GE, LE, CHI = "–", "—", "≥", "≤", "χ²"
LAST_MONTH_REPORTED = 120  # survival at 150 months is not reported because few teeth remain at risk


# ---------------------------------------------------------------- number formatting
def fx(x, digits: int) -> str:
    """Fixed number of decimals, with exact halves rounded away from zero."""
    return str(Decimal(float(x)).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def minus(text: str) -> str:
    return text.replace("-", "−")


def p_value(p) -> str:
    return "<0.001" if p < 0.001 else fx(p, 3) if p < 0.1 else fx(p, 2)


def hr_ci(row) -> str:
    return f"{fx(row['hr'], 2)} ({fx(row['lower_95'], 2)}{DASH}{fx(row['upper_95'], 2)})"


def n_pct(n, pct) -> str:
    return f"{int(n)} ({fx(pct, 1)})"


def symbols(label: str) -> str:
    """4-6 mm becomes 4–6 mm, >=10 mm becomes ≥10 mm; the hyphen of a word such as non-molar stays."""
    return re.sub(r"(?<=\d)-(?=\d)", DASH, label.replace(">=", GE).replace("<=", LE))


def test(row, three_decimals: bool = True) -> str:
    p = row["p"]
    shown = "< 0.001" if p < 0.001 else "= " + (fx(p, 3) if three_decimals else p_value(p))
    return f"{CHI} = {fx(row['chisq'], 2)}, df = {int(row['df'])}, P {shown}"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / f"{name}.csv")


def write(name: str, header: list, rows: list) -> None:
    pd.DataFrame(rows, columns=header).to_csv(TABLES / f"{name}.csv", index=False, encoding="utf-8-sig")
    print("written", TABLES / f"{name}.csv")


def term(models: pd.DataFrame, model: str, name: str) -> pd.Series:
    hit = models[(models["model"] == model) & (models["term"] == name)]
    if len(hit) != 1:
        raise SystemExit(f"term {name} of {model}: {len(hit)} rows")
    return hit.iloc[0]


# ---------------------------------------------------------------- Table 1
def table1() -> None:
    t, d = read("table1"), read("analysis_dataset")
    n = [len(d), int((d["extracted"] == 0).sum()), int((d["extracted"] == 1).sum())]
    order = ["Age, years", "Sex", "Initial probing depth, mm", "Initial probing depth group", "Tooth type",
             "Tooth position", "Smoking", "Diabetes mellitus", "Hypertension", "Periodontitis stage",
             "Supportive periodontal care interval", "Radiographic furcation involvement, molars"]
    rows = []
    for variable in order:
        part = t[t["variable"] == variable]
        if list(part["level"]) == ["mean (SD)"]:  # reported as mean ± standard deviation
            cells = [str(part.iloc[0][c]).replace(" (", " ± ").rstrip(")") for c in ("total", "retained", "extracted")]
            rows.append([variable, *cells])
            continue
        rows.append([variable, "", "", ""])
        rows += [[symbols(r["level"]), r["total"], r["retained"], r["extracted"]] for _, r in part.iterrows()]
    write("Table1", ["Variable", f"Total (n = {n[0]})", f"Retained (n = {n[1]})", f"Extracted (n = {n[2]})"], rows)


# ---------------------------------------------------------------- Table 2
def table2() -> None:
    m, u = read("cox_models"), read("unadjusted_models")
    u = u.assign(model="Unadjusted")
    continuous = "Model 2, continuous probing depth"

    def cells(model, name, source=m):
        r = term(source, model, name)
        return [hr_ci(r), p_value(r["p"])]

    def line(label, name, model1=True):
        return [label, *cells("Unadjusted", name, u), *(cells("Model 1", name) if model1 else [DASH, ""]),
                *cells("Model 2", name)]

    reference = ["1.00 (reference)", ""] * 3
    rows = [
        ["Initial probing depth", *[""] * 6],
        [f"4{DASH}6 mm", *reference],
        line(f"7{DASH}9 mm", "pd7-9 mm"),
        line(f"{GE}10 mm", "pd>=10 mm"),
        ["Per 1 mm increase", *cells("Unadjusted", "probing_depth_mm", u), DASH, "", *cells(continuous, "probing_depth_mm")],
        ["Tooth type", *[""] * 6],
        ["Non-molar", *reference],
        line("Molar", "molar"),
        line("Age, per year", "age"),
        line("Female (vs male)", "female"),
        line("Currently smoking", "smoking", model1=False),
        line("Diabetes mellitus", "diabetes", model1=False),
        line("Hypertension", "hypertension", model1=False),
    ]
    write("Table2", ["Variable", "Unadjusted, HR (95% CI)", "P", "Model 1, HR (95% CI)", "P",
                     "Model 2, HR (95% CI)", "P"], rows)


# ---------------------------------------------------------------- Table 3
def table3() -> None:
    g, km, m = read("extraction_by_group"), read("km_estimates"), read("cox_models")
    model = "Model 2, molars subdivided by FI"

    def line(label, grouping, group, name=None, reference=False):
        x = g[(g["grouping"] == grouping) & (g["group"] == group)].iloc[0]
        s = km[(km["grouping"] == grouping) & (km["group"] == group)].set_index("month")["survival_pct"]
        hr = ["1.00 (reference)", ""] if reference else ["", ""]
        if name:
            r = term(m, model, name)
            hr = [hr_ci(r), p_value(r["p"])]
        return [label, int(x["teeth"]), n_pct(x["extracted"], x["extracted_pct"]), fx(s[60], 1), fx(s[120], 1), *hr]

    rows = [
        line("Non-molar", "furcation", "Non-molar", reference=True),
        line("Anterior", "tooth_position", "Anterior"),
        line("Premolar", "tooth_position", "Premolar"),
        line("Molar without furcation involvement", "furcation", "Molar without FI", "fiMolar without FI"),
        line("Molar with furcation involvement", "furcation", "Molar with FI", "fiMolar with FI"),
    ]
    write("Table3", ["Tooth group", "Teeth", "Extracted, n (%)", "5-year survival, %", "10-year survival, %",
                     "Adjusted HR (95% CI)", "P"], rows)


# ---------------------------------------------------------------- S1 File
def table_a() -> None:
    s = read("sensitivity_analyses")
    labels = {"Supportive periodontal care interval added": "Supportive periodontal care interval added to the model"}
    rows = []
    for model in s["model"].drop_duplicates():
        pd10, molar = term(s, model, "pd>=10 mm"), term(s, model, "molar")
        rows.append([labels.get(model, model), int(pd10["teeth"]), int(pd10["extractions"]), hr_ci(pd10), hr_ci(molar)])
    write("S1_TableA", ["Analysis", "Teeth", "Events", f"PD {GE}10 mm vs 4{DASH}6 mm, HR (95% CI)",
                        "Molar vs non-molar, HR (95% CI)"], rows)


def table_b() -> None:
    km = read("km_estimates")
    months = sorted(km["month"].unique())
    header = ["Group", "Baseline", *[f"{int(x)} months" for x in months[1:]]]

    def block(grouping, group, label, interval=False):
        x = km[(km["grouping"] == grouping) & (km["group"] == group)].set_index("month")
        reported = [mo for mo in months if mo <= LAST_MONTH_REPORTED]
        survival = ["100" if x.loc[mo, "survival_pct"] == 100 else fx(x.loc[mo, "survival_pct"], 1) for mo in reported]
        out = [[f"{label}, at risk", *[int(x.loc[mo, "n_risk"]) for mo in months]],
               [f"{label}, survival (%)", *survival, *[EM] * (len(months) - len(reported))]]
        if interval:
            ci = [EM] + [f"{fx(x.loc[mo, 'lower_95'], 1)}{DASH}{fx(x.loc[mo, 'upper_95'], 1)}" for mo in reported[1:]]
            out.append([f"{label}, 95% CI", *ci, *[EM] * (len(months) - len(reported))])
        return out

    rows = block("overall", "Overall", "Overall", interval=True)
    for title, grouping, groups in [
            ("Initial probing depth", "probing_depth", ["4-6 mm", "7-9 mm", ">=10 mm"]),
            ("Tooth position", "tooth_position", ["Anterior", "Premolar", "Molar"]),
            ("Tooth type and furcation involvement", "furcation", ["Non-molar", "Molar without FI", "Molar with FI"])]:
        rows.append([title, *[""] * len(months)])
        for group in groups:
            rows += block(grouping, group, symbols(group))
    write("S1_TableB", header, rows)


def table_c() -> None:
    ph = read("proportional_hazards_tests")
    labels = {"pd": "Initial probing depth (3 categories)", "molar": "Tooth type (molar vs non-molar)", "age": "Age",
              "female": "Sex (female vs male)", "smoking": "Smoking", "diabetes": "Diabetes mellitus",
              "hypertension": "Hypertension", "GLOBAL": "Global test"}
    rows = [[labels[r["term"]], fx(r["chisq"], 2), int(r["df"]), p_value(r["p"])]
            for _, r in ph[ph["model"] == "Model 2"].iterrows()]
    write("S1_TableC", ["Covariate", "Chi-square", "df", "P"], rows)


def table_d() -> None:
    m, fit = read("cox_models"), read("cox_fit_statistics").set_index("model")
    models = {
        "Model 1": "Model 1",
        "Model 2": "Model 2 (fully adjusted)",
        "Model 2, continuous probing depth": "Model 2 with initial probing depth entered continuously",
        "Model 2, molars subdivided by FI": "Model 2 with molars subdivided by radiographic furcation involvement",
        "Model 2 covariates, molars only": "Model 2 covariates in molars only, with radiographic furcation involvement",
    }
    terms = {
        "pd7-9 mm": f"Initial probing depth 7{DASH}9 mm (vs 4{DASH}6 mm)",
        "pd>=10 mm": f"Initial probing depth {GE}10 mm (vs 4{DASH}6 mm)",
        "probing_depth_mm": "Initial probing depth, per 1 mm",
        "molar": "Molar (vs non-molar)",
        "fiMolar without FI": "Molar without furcation involvement (vs non-molar)",
        "fiMolar with FI": "Molar with furcation involvement (vs non-molar)",
        "fi_present": "Furcation involvement (molars with vs without)",
        "age": "Age, per year", "female": "Female (vs male)", "smoking": "Currently smoking",
        "diabetes": "Diabetes mellitus", "hypertension": "Hypertension",
    }
    rows = []
    for model, label in models.items():
        f = fit.loc[model]
        rows.append([f"{label} ({int(f['teeth'])} teeth, {int(f['extractions'])} events)", "", "", "", ""])
        for _, r in m[m["model"] == model].iterrows():
            rows.append([terms[r["term"]], minus(fx(r["coefficient"], 3)), fx(r["robust_se"], 3), hr_ci(r), p_value(r["p"])])
        rows += [
            ["Log partial likelihood (null model)", minus(f"{fx(f['loglik'], 2)} ({fx(f['loglik_null'], 2)})"), "", "", ""],
            ["Akaike information criterion", fx(f["aic"], 2), "", "", ""],
            ["Concordance (SE)", f"{fx(f['concordance'], 3)} ({fx(f['concordance_se'], 3)})", "", "", ""],
            [f"Robust Wald test, {CHI} (df)", f"{fx(f['wald_chisq'], 2)} ({int(f['wald_df'])})", "", "", p_value(f["wald_p"])],
        ]
    write("S1_TableD", ["Model and term", "Coefficient", "Robust SE", "HR (95% CI)", "P"], rows)


def table_e() -> None:
    f, molars = read("furcation_definitions"), int(read("examiner_agreement").iloc[0]["molars"])
    labels = {"both": "Both examiners (primary)", "either": "Either examiner", "consensus": "Consensus after discussion"}
    rows = []
    for definition, label in labels.items():
        x = f[f["definition"] == definition]
        first = x.iloc[0]
        present, absent = int(first["molars_with_fi"]), molars - int(first["molars_with_fi"])
        rows.append([
            label, n_pct(present, 100 * present / molars),
            n_pct(first["extracted_with_fi"], 100 * first["extracted_with_fi"] / present),
            n_pct(first["extracted_without_fi"], 100 * first["extracted_without_fi"] / absent),
            hr_ci(term(x, "Molars only", "fi_present")), hr_ci(term(x, "All teeth", "fiMolar without FI")),
            hr_ci(term(x, "All teeth", "fiMolar with FI"))])
    write("S1_TableE", ["Definition of furcation involvement", "Molars with FI, n (%)",
                        "Extracted, molars with FI, n (%)", "Extracted, molars without FI, n (%)",
                        "Molars with vs without FI, HR (95% CI)", "Molar without FI vs non-molar, HR (95% CI)",
                        "Molar with FI vs non-molar, HR (95% CI)"], rows)


def notes() -> None:
    """Numbers given in the notes below the tables of S1 File."""
    lr = read("logrank").set_index("grouping")
    km, g = read("km_estimates"), read("extraction_by_group")
    ph, a = read("proportional_hazards_tests"), read("examiner_agreement").iloc[0]
    at_risk = lambda grouping, group, month: int(km[(km["grouping"] == grouping) & (km["group"] == group)
                                                    & (km["month"] == month)]["n_risk"].iloc[0])
    anterior = g[(g["grouping"] == "tooth_position") & (g["group"] == "Anterior")].iloc[0]
    continuous, by_fi = "Model 2, continuous probing depth", "Model 2, molars subdivided by FI"
    rows = [
        ["Table B", "Log-rank test, initial probing depth groups", test(lr.loc["probing_depth"])],
        ["Table B", "Log-rank test, molar versus non-molar", test(lr.loc["tooth_type"])],
        ["Table B", "Log-rank test, tooth position", test(lr.loc["tooth_position"])],
        ["Table B", "Log-rank test, tooth type and furcation involvement", test(lr.loc["furcation"])],
        ["Table B", "Teeth at risk at 150 months", at_risk("overall", "Overall", 150)],
        ["Table B", "Anterior teeth extracted", f"{int(anterior['extracted'])} of {int(anterior['teeth'])}"],
        ["Table B", "Molars with furcation involvement at risk at 120 months", at_risk("furcation", "Molar with FI", 120)],
        ["Table C", "Probing depth entered continuously, test for probing depth",
         f"P = {p_value(term(ph, continuous, 'probing_depth_mm')['p'])}"],
        ["Table C", "Probing depth entered continuously, global test",
         test(term(ph, continuous, "GLOBAL"), three_decimals=False)],
        ["Table C", "Molars subdivided by furcation involvement, global test",
         test(term(ph, by_fi, "GLOBAL"), three_decimals=False)],
        ["Table E", "Molars read", f"{int(a['molars'])} molars ({int(a['maxillary_molars'])} maxillary, "
                                   f"{int(a['mandibular_molars'])} mandibular)"],
        ["Table E", "Agreement of the two examiners",
         f"{fx(a['agreement_pct'], 1)}% of molars (kappa {fx(a['kappa'], 2)}, 95% CI {fx(a['lower_95'], 2)}{DASH}{fx(a['upper_95'], 2)})"],
    ]
    write("S1_table_notes", ["Table", "Item", "Value"], rows)


if __name__ == "__main__":
    TABLES.mkdir(parents=True, exist_ok=True)
    for build in (table1, table2, table3, table_a, table_b, table_c, table_d, table_e, notes):
        build()
