# Analysis code: long-term tooth survival after guided tissue regeneration

Code for the analyses reported in:

> Kim YJ, Kim SJ, Lee S, Chung JE, Cho HJ, Ku Y. Long-term tooth survival after guided tissue
> regeneration and baseline factors associated with tooth loss: A retrospective cohort study.

Python prepares the data, computes the descriptive results, draws the figures and assembles the
tables. R fits all survival models. The code produces every table and figure of the article and of
its supporting information (S1 File).

## Data

The study data are not publicly available and are not part of this repository. The Data
Availability Statement of the article explains how to request access.

- `data/simulated_example.csv` is an artificial data set for testing the code. Every value was
  drawn at random and no patient record was used. Results obtained with it do not match the
  article and have no clinical meaning.
- `data/README.md` is the codebook. It defines every input variable and its coding, every derived
  variable, the models and their terms, and the columns of all output tables.
- The code starts from a de-identified table with one row per treated tooth. The transcription of
  the hospital records into that table is not part of this repository.

Do not add study data to this repository. The file `.gitignore` excludes everything in `data/`
except the three files kept here, and everything in `output/`.

## Files

| Step | File | Language | What it does |
|---|---|---|---|
| 1 | `python/01_prepare_data.py` | Python | Checks the input table, applies the membrane criterion and derives the analysis variables |
| 2 | `python/02_descriptive.py` | Python | Follow-up, extraction rates, baseline characteristics, extraction by group, examiner agreement |
| 3 | `R/03_survival_analysis.R` | R | Kaplan-Meier estimates, log-rank tests, Cox models, linearity and proportional hazards tests, sensitivity analyses |
| 4 | `python/04_figures.py` | Python | Fig 1 (flow chart), Fig 2 and Fig 3 (Kaplan-Meier curves) |
| 5 | `python/05_tables.py` | Python | Tables 1 to 3 and Tables A to E of S1 File in the layout of the article |

`python/simulate_example_data.py` creates `data/simulated_example.csv`.

## Software

| | Version used | Packages |
|---|---|---|
| Python | 3.13 | pandas 3.0.5, numpy 2.5.3, matplotlib 3.11.2, pillow 13.0.0 (`requirements.txt`) |
| R | 4.5.3 | survival 3.8-9, splines (part of base R) |

## How to run

Run the commands from the top folder of this repository, in this order.

```bash
pip install -r requirements.txt
Rscript -e 'install.packages("survival")'   # only if survival is not installed

python  python/01_prepare_data.py data/simulated_example.csv
python  python/02_descriptive.py
Rscript R/03_survival_analysis.R
python  python/04_figures.py
python  python/05_tables.py
```

All results are written to `output/`. To repeat the published analysis, give the path of the study
table to step 1 in place of `data/simulated_example.csv`. The table must have the format described
in `data/README.md`.

## Results of the article and where they are produced

### Tables and figures

| In the article | File in `output/` | Produced from |
|---|---|---|
| Fig 1 | `Fig1.tif` | `cohort_flow.csv`, `cohort_summary.csv`, `data/flow_chart_counts.csv` |
| Fig 2, Fig 3 | `Fig2.tif`, `Fig3.tif` | `km_curves.csv`, `logrank.csv` |
| Table 1 | `tables/Table1.csv` | `table1.csv` |
| Table 2 | `tables/Table2.csv` | `unadjusted_models.csv`, `cox_models.csv` |
| Table 3 | `tables/Table3.csv` | `extraction_by_group.csv`, `km_estimates.csv`, `cox_models.csv` |
| Table A in S1 File | `tables/S1_TableA.csv` | `sensitivity_analyses.csv` |
| Table B in S1 File | `tables/S1_TableB.csv` | `km_estimates.csv` |
| Table C in S1 File | `tables/S1_TableC.csv` | `proportional_hazards_tests.csv` |
| Table D in S1 File | `tables/S1_TableD.csv` | `cox_models.csv`, `cox_fit_statistics.csv` |
| Table E in S1 File | `tables/S1_TableE.csv` | `furcation_definitions.csv`, `examiner_agreement.csv` |
| Notes below the tables of S1 File | `tables/S1_table_notes.csv` | `logrank.csv`, `km_estimates.csv`, `proportional_hazards_tests.csv`, `examiner_agreement.csv` |

### Results given in the text

| Result | File in `output/` |
|---|---|
| Numbers of patients and teeth, follow-up, tooth-years, extraction rates, reasons for extraction, periodontitis stage, supportive periodontal care interval | `cohort_flow.csv`, `cohort_summary.csv` |
| Means of age and initial probing depth in retained and extracted teeth | `table1.csv` |
| Proportion of teeth retained or extracted by initial probing depth, tooth position and furcation involvement | `extraction_by_group.csv` |
| Conditional survival at 5 and 10 years, teeth at risk, survival by group | `km_estimates.csv` |
| Log-rank tests | `logrank.csv` |
| Hazard ratios of the adjusted models, including tooth position in three categories and posterior teeth only | `cox_models.csv` |
| Linearity of initial probing depth | `linearity_test.csv` |
| Proportional hazards tests | `proportional_hazards_tests.csv` |
| Sensitivity analyses | `sensitivity_analyses.csv` |
| Examiner agreement and alternative definitions of furcation involvement | `examiner_agreement.csv`, `furcation_definitions.csv` |

## Notes on the analysis

- Time is in months since surgery. Patients who lost a treated tooth before 12 months were not
  eligible, so no event occurs before 12 months.
- All Cox models use Efron's method for ties and a sandwich variance clustered on the patient.
- The analysis of one randomly selected tooth per patient uses seed 20260726. The selected teeth
  also depend on the row order of the input table.
- The numbers of patients excluded at screening are not contained in the tooth-level table. Fig 1
  takes them from `data/flow_chart_counts.csv`.
- The figures are written as RGB TIFF files at 600 dpi. Arial is used when it is installed, and
  Liberation Sans otherwise.

## License

MIT License (see `LICENSE`).
