# Codebook

This codebook describes every variable that the code reads, derives or writes. The study data are
not part of this repository. `simulated_example.csv` has the same columns as the study table and
contains random values only.

Contents:

1. [Structure of the input table](#1-structure-of-the-input-table)
2. [Input variables](#2-input-variables)
3. [Derived variables](#3-derived-variables)
4. [Models and model terms](#4-models-and-model-terms)
5. [Output tables](#5-output-tables)

## 1. Structure of the input table

The code reads two files. The tooth-level table is described here and in sections 2 and 3. The
second file, `flow_chart_counts.csv`, holds three numbers for the flow chart and is described at
the end of section 2.

- One comma-separated text file (UTF-8) with a header row.
- **One row per treated tooth.** A patient who had several teeth treated has several rows, and all
  of them carry the same `patient_id`.
- "Level" in the tables below says whether a value belongs to the tooth or to the patient. A
  patient-level value is repeated on every row of that patient.
- Yes/no variables are coded `0` = no and `1` = yes.
- An empty cell means "not applicable" or "not recorded". The tables say where an empty cell is
  allowed.
- All 19 columns of section 2 must be present. The column order is free.

`python/01_prepare_data.py` stops with an error message if

- a column is missing,
- a combination of `patient_id` and `tooth_no` occurs twice,
- a row has `months` below 12,
- a molar with a barrier membrane has an empty furcation reading.

It then removes the rows with `membrane` = 0, because guided tissue regeneration is defined by the
placement of a barrier membrane. The remaining rows are the analysis cohort.

## 2. Input variables

### Identification and outcome

| Column | Level | Values | Definition | Empty cell |
|---|---|---|---|---|
| `patient_id` | Patient | Text | Study code of the patient. It is not a hospital number. It defines the clusters for the robust variance of the Cox models and the patients from whom one tooth is drawn in a sensitivity analysis. | Not allowed |
| `tooth_no` | Tooth | Integer, 11 to 48 | Tooth number in FDI two-digit notation. First digit: quadrant (1 upper right, 2 upper left, 3 lower left, 4 lower right). Second digit: position from the midline (1 to 3 anterior, 4 and 5 premolar, 6 to 8 molar). | Not allowed |
| `extracted` | Tooth | 0, 1 | Outcome. 1 = the treated tooth was extracted for any reason during follow-up. 0 = the tooth was retained at the last documented visit and is censored there. | Not allowed |
| `months` | Tooth | Integer, 12 or more | Time in months from the date of surgery to extraction (`extracted` = 1) or to the last documented visit (`extracted` = 0). Patients with less than 12 months of follow-up or with a treated tooth extracted before 12 months were not eligible. | Not allowed |
| `extraction_reason` | Tooth | `periodontal`, `root_fracture`, `undetermined` | Reason for extraction, classified from the chart entry made at the time of extraction. `periodontal`: findings such as tooth mobility, deep periodontal pockets or abscess were recorded. `root_fracture`: a fracture was recorded. `undetermined`: no diagnosis was recorded or the tooth was extracted at another clinic. | Empty when `extracted` = 0 |

### Patient characteristics

| Column | Level | Values | Definition | Empty cell |
|---|---|---|---|---|
| `age` | Tooth | Integer, years | Age at the surgery of this tooth. Teeth of one patient treated in different years have different values. | Not allowed |
| `sex` | Patient | `male`, `female` | Sex. | Not allowed |
| `smoking` | Patient | 0, 1 | Current smoking reported at the first dental visit. 0 = not currently smoking, which includes former smokers. 1 = currently smoking. | Not allowed |
| `diabetes` | Patient | 0, 1 | Diagnosis of diabetes mellitus reported by the patient in the medical history taken at the first dental visit. | Not allowed |
| `hypertension` | Patient | 0, 1 | Diagnosis of hypertension reported by the patient in the medical history taken at the first dental visit. | Not allowed |
| `stage` | Patient | 3, 4 | Periodontitis stage according to the 2018 classification. 3 = stage III, 4 = stage IV. Used in Table 1 only. | Allowed only when `membrane` = 0 |
| `recall_months` | Patient | Integer, months | Supportive periodontal care interval. It was estimated from the dates of the maintenance visits and recorded as the recall interval closest to the patient's usual interval. It was determined after surgery. Used in Table 1 and in one sensitivity analysis. | Allowed only when `membrane` = 0 |

### Tooth and surgery

| Column | Level | Values | Definition | Empty cell |
|---|---|---|---|---|
| `probing_depth_mm` | Tooth | Integer, mm, 4 or more | Initial probing depth: the deepest probing depth at the preoperative examination on the day of surgery, measured at six sites per tooth (three buccal, three lingual) with a UNC-15 periodontal probe. | Not allowed |
| `membrane` | Tooth | 0, 1 | A collagen barrier membrane was placed at surgery. Rows with 0 are not part of the analysis cohort. | Not allowed |
| `xenograft` | Tooth | 0, 1 | Deproteinized bovine bone mineral was placed at surgery. | Not allowed |
| `autogenous_bone` | Tooth | 0, 1 | Autogenous bone was placed at surgery. | Not allowed |

### Radiographic furcation involvement

Furcation involvement was assessed for molars only, on the preoperative periapical radiograph. It
was recorded as present when radiolucency was observed in the furcation area or when the alveolar
bone crest was located apical to the furcation entrance. The degree was not classified.

| Column | Level | Values | Definition | Empty cell |
|---|---|---|---|---|
| `fi_examiner1` | Tooth | 0, 1 | Reading of the first examiner, made independently of the second. 0 = absent, 1 = present. | Empty for non-molars |
| `fi_examiner2` | Tooth | 0, 1 | Reading of the second examiner, made independently of the first. 0 = absent, 1 = present. | Empty for non-molars |
| `fi_consensus` | Tooth | 0, 1 | Reading agreed by the two examiners after discussion. 0 = absent, 1 = present. | Empty for non-molars |

### Screening counts for the flow chart

`flow_chart_counts.csv` has the columns `measure` and `value`. It holds the numbers of patients who
were identified from the departmental records but were not eligible. These patients are not in the
tooth-level table, so the numbers cannot be calculated from it. They are used only for Fig 1.

| Measure | Meaning |
|---|---|
| `excluded_incomplete_records` | Patients excluded because of incomplete records |
| `excluded_extraction_before_12_months` | Patients excluded because a treated tooth was extracted before 12 months |
| `excluded_followup_below_12_months` | Patients excluded because follow-up was shorter than 12 months |

## 3. Derived variables

`python/01_prepare_data.py` calculates these variables for the analysis cohort and writes them,
together with the input variables, to `output/analysis_dataset.csv`. None of them has empty cells.

| Column | Values | Rule | Derived from |
|---|---|---|---|
| `pd_group` | 1, 2, 3 | Initial probing depth category. 1 = 4 to 6 mm (`probing_depth_mm` of 6 or less). 2 = 7 to 9 mm. 3 = 10 mm or greater. | `probing_depth_mm` |
| `position` | 1, 2, 3 | Tooth position from the second digit of `tooth_no`. 1 = anterior (digits 1 to 3). 2 = premolar (4 and 5). 3 = molar (6 to 8). | `tooth_no` |
| `molar` | 0, 1 | Tooth type. 1 = molar (`position` = 3). 0 = non-molar (anterior tooth or premolar). | `tooth_no` |
| `maxillary` | 0, 1 | Arch. 1 = maxillary tooth (`tooth_no` below 30). 0 = mandibular tooth. Used to describe the molars that were read (Table E in S1 File). | `tooth_no` |
| `female` | 0, 1 | 1 = female, 0 = male. | `sex` |
| `extracted_periodontal` | 0, 1 | Outcome of one sensitivity analysis. 1 = extracted for a periodontal reason (`extracted` = 1 and `extraction_reason` = `periodontal`). 0 = retained, or extracted for another or an undetermined reason. Such a tooth is censored at the time of its extraction. | `extracted`, `extraction_reason` |
| `recall_group` | 1, 2, 3 | Supportive periodontal care interval category. 1 = 4 months or less. 2 = more than 4 and up to 6 months. 3 = more than 6 months. No interval of 5, 7 or 8 months was recorded in the study, so the categories are reported as 4 months or less, 6 months, and 9 months or more. | `recall_months` |
| `fi_group_both` | 0, 1, 2 | Primary definition of radiographic furcation involvement: present when both examiners recorded it. 0 = non-molar. 1 = molar without furcation involvement. 2 = molar with furcation involvement (`fi_examiner1` = 1 and `fi_examiner2` = 1). | `tooth_no`, `fi_examiner1`, `fi_examiner2` |
| `fi_group_either` | 0, 1, 2 | Alternative definition: present when at least one examiner recorded it. Coded as `fi_group_both`. | `tooth_no`, `fi_examiner1`, `fi_examiner2` |
| `fi_group_consensus` | 0, 1, 2 | Alternative definition: present according to the reading agreed after discussion. Coded as `fi_group_both`. | `tooth_no`, `fi_consensus` |

## 4. Models and model terms

`R/03_survival_analysis.R` fits Cox proportional hazards models with time `months` and event
`extracted`, unless stated otherwise. All models use Efron's method for ties and a sandwich variance
clustered on `patient_id`.

### Factors built in R

| Name in R | Built from | Categories (the first is the reference) |
|---|---|---|
| `pd` | `pd_group` | `4-6 mm`, `7-9 mm`, `>=10 mm` |
| `position` | `position` | `Anterior`, `Premolar`, `Molar` |
| `fi` | `fi_group_both` | `Non-molar`, `Molar without FI`, `Molar with FI` |
| `recall` | `recall_group` | `6 months` (reference), `<=4 months`, `>=9 months` |
| `fi_present` | `fi` in molars | 0 = molar without furcation involvement, 1 = molar with furcation involvement |

### Terms in the output tables

A hazard ratio above 1 means a higher hazard of extraction.

| Term | The hazard ratio compares |
|---|---|
| `pd7-9 mm` | Initial probing depth of 7 to 9 mm with 4 to 6 mm |
| `pd>=10 mm` | Initial probing depth of 10 mm or greater with 4 to 6 mm |
| `probing_depth_mm` | Each additional millimeter of initial probing depth |
| `molar` | Molars with non-molars |
| `positionPremolar` | Premolars with anterior teeth |
| `positionMolar` | Molars with anterior teeth |
| `fiMolar without FI` | Molars without radiographic furcation involvement with non-molars |
| `fiMolar with FI` | Molars with radiographic furcation involvement with non-molars |
| `fi_present` | Molars with radiographic furcation involvement with molars without it |
| `age` | Each additional year of age at surgery |
| `female` | Female with male patients |
| `smoking` | Currently smoking with not currently smoking |
| `diabetes` | Diabetes mellitus with no diabetes mellitus |
| `hypertension` | Hypertension with no hypertension |

In `proportional_hazards_tests.csv`, the terms `pd` and `fi` are the tests for all categories of
that factor together, and `GLOBAL` is the global test of the model.

### Models

"Covariates" stands for `age + female + smoking + diabetes + hypertension`.

| Model name in the output tables | Terms | Teeth analyzed |
|---|---|---|
| `Unadjusted` | One of `pd`, `probing_depth_mm`, `molar`, `age`, `female`, `smoking`, `diabetes`, `hypertension` | All |
| `Model 1` | `pd + molar + age + female` | All |
| `Model 2` | `pd + molar` + covariates | All |
| `Model 2, continuous probing depth` | `probing_depth_mm + molar` + covariates | All |
| `Model 2, molars subdivided by FI` | `pd + fi` + covariates | All |
| `Model 2 covariates, molars only` | `pd + fi_present` + covariates | Molars |
| `Model 2, tooth position in 3 categories` | `pd + position` + covariates | All |
| `Model 2, posterior teeth only` | `pd + molar` + covariates | Premolars and molars |
| `Primary analysis` | Same as `Model 2` | All |
| `One randomly selected tooth per patient` | Same as `Model 2` | One tooth drawn at random from each patient (seed 20260726) |
| `Extraction for periodontal reasons as the outcome` | Same as `Model 2`, with event `extracted_periodontal` | All |
| `Supportive periodontal care interval added` | `Model 2` + `recall` | All |
| `Molars only`, `All teeth` (in `furcation_definitions.csv`) | `pd + fi_present` + covariates, and `pd + fi` + covariates, for each definition of furcation involvement | Molars, and all |

The linearity of initial probing depth is tested in `Model 2` with `probing_depth_mm` replaced by a
natural cubic spline with 3 degrees of freedom.

## 5. Output tables

All files are written to `output/`.

### Columns used in several tables

| Column | Meaning |
|---|---|
| `model` | Model name, see section 4 |
| `term` | Model term, see section 4 |
| `coefficient` | Log hazard ratio |
| `robust_se` | Robust standard error of the coefficient, clustered on the patient |
| `hr` | Hazard ratio |
| `lower_95`, `upper_95` | Limits of the 95% confidence interval |
| `p` | Two-sided P value |
| `chisq`, `df` | Chi-square statistic and its degrees of freedom |
| `teeth`, `extractions` | Number of teeth and of extractions in the model |
| `grouping` | Variable that defines the groups: `overall`, `probing_depth` (`pd_group`), `tooth_type` (`molar`), `tooth_position` (`position`) or `furcation` (`fi_group_both`). In `extraction_by_group.csv` also `furcation_either` and `furcation_consensus`. |
| `group` | Category of that variable |

### Tables

| File | One row per | Columns not explained above |
|---|---|---|
| `analysis_dataset.csv` | Tooth in the analysis cohort | Sections 2 and 3 |
| `cohort_flow.csv` | Count | `measure`, `value`. `eligible_teeth`, `eligible_patients`: rows and patients of the input table. `teeth_without_membrane`: rows removed because `membrane` = 0. `analyzed_teeth`, `analyzed_patients`: analysis cohort. |
| `cohort_summary.csv` | Summary measure | `measure`, `value`, see below |
| `table1.csv` | Category of a baseline characteristic | `variable`, `level`; `total`, `retained`, `extracted`: mean (standard deviation) or number (percentage) of all teeth, of retained teeth and of extracted teeth. Percentages for furcation involvement refer to molars. |
| `extraction_by_group.csv` | Grouping and category | `teeth`: teeth in the category. `retained`, `retained_pct`: retained teeth, as a number and as a percentage of the category. `extracted`, `extracted_pct`: extracted teeth, likewise. |
| `examiner_agreement.csv` | One row | `molars`: molars read. `maxillary_molars`, `mandibular_molars`: these molars by arch. `agreed`: molars with the same reading from both examiners. `agreement_pct`: percentage agreement. `kappa`: Cohen's kappa with its 95% confidence interval. |
| `km_estimates.csv` | Group and time point (0, 30, 60, 90, 120 and 150 months) | `month`; `n_risk`: teeth at risk; `survival_pct`: Kaplan-Meier estimate of cumulative survival in percent, with its 95% confidence interval |
| `km_curves.csv` | Group and event or censoring time | `time` in months; `n_risk`; `survival`: Kaplan-Meier estimate as a proportion. Read by `python/04_figures.py`. |
| `logrank.csv` | Grouping | Log-rank test across the groups |
| `cox_models.csv` | Model and term | None |
| `cox_fit_statistics.csv` | Model | `loglik_null`, `loglik`: log partial likelihood without and with the terms. `aic`: Akaike information criterion. `concordance`, `concordance_se`: concordance and its standard error. `wald_chisq`, `wald_df`, `wald_p`: Wald test of all terms. |
| `unadjusted_models.csv` | Term | Each variable entered alone |
| `linearity_test.csv` | One row | Robust Wald test of the nonlinear spline terms of initial probing depth |
| `proportional_hazards_tests.csv` | Model and term | Test based on scaled Schoenfeld residuals |
| `sensitivity_analyses.csv` | Analysis and term | Only the terms `pd>=10 mm` and `molar` are kept |
| `furcation_definitions.csv` | Definition of furcation involvement and term | `definition`: `both`, `either` or `consensus`. `molars_with_fi`: molars with furcation involvement. `extracted_with_fi`, `extracted_without_fi`: extractions among molars with and without it. |
| `R_session_info.txt` | | R and package versions of the run |
| `Fig1.tif`, `Fig2.tif`, `Fig3.tif` | | Figures of the article |

### Tables in the layout of the article

`python/05_tables.py` writes these files to `output/tables/`. Their rows, columns and number formats
are those of the article. Hazard ratios are given with 95% confidence intervals, and P values below
0.001 are shown as `<0.001`.

| File | Table in the article |
|---|---|
| `Table1.csv` | Table 1. Characteristics of the teeth according to survival status |
| `Table2.csv` | Table 2. Cox proportional hazards models for tooth loss |
| `Table3.csv` | Table 3. Tooth loss according to tooth type and radiographic furcation involvement of molars |
| `S1_TableA.csv` | Table A in S1 File. Sensitivity analyses of the fully adjusted model |
| `S1_TableB.csv` | Table B in S1 File. Kaplan-Meier survival estimates and numbers at risk |
| `S1_TableC.csv` | Table C in S1 File. Proportional hazards diagnostics |
| `S1_TableD.csv` | Table D in S1 File. Full results of the Cox proportional hazards models |
| `S1_TableE.csv` | Table E in S1 File. Radiographic furcation involvement: examiner agreement and alternative definitions |
| `S1_table_notes.csv` | Numbers given in the notes below Tables B, C and E of S1 File. Columns: `Table`, `Item`, `Value`. |

### Measures in `cohort_summary.csv`

| Measure | Meaning |
|---|---|
| `teeth`, `patients` | Teeth and patients in the analysis cohort |
| `extractions`, `extracted_pct` | Extracted teeth, as a number and as a percentage of all teeth |
| `followup_median`, `followup_q1`, `followup_q3`, `followup_min`, `followup_max` | Median, quartiles, minimum and maximum of `months` |
| `tooth_years_at_risk` | Time at risk in tooth-years, counted from 12 months after surgery |
| `rate_per_1000_tooth_months` | Extractions per 1,000 tooth-months at risk |
| `rate_12_to_60_months`, `rate_after_60_months` | The same rate for the time from 12 to 60 months and for the time after 60 months |
| `extractions_after_60_months` | Extractions later than 60 months after surgery |
| `teeth_per_patient_mean`, `teeth_per_patient_min`, `teeth_per_patient_max` | Treated teeth per patient |
| `xenograft_teeth` | Teeth that received bovine bone mineral |
| `xenograft_and_autogenous_teeth` | Teeth that received bovine bone mineral and autogenous bone |
| `stage_III_patients`, `stage_IV_patients` | Patients by periodontitis stage |
| `recall_4_months_or_less_patients`, `recall_6_months_patients`, `recall_9_months_or_more_patients` | Patients by `recall_group` |
| `extractions_periodontal`, `extractions_root_fracture`, `extractions_undetermined` | Extractions by `extraction_reason` |
