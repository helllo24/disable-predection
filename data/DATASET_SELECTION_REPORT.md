# DATASET SELECTION & PROVENANCE AUDIT REPORT

**Project**: Diabetes Prediction Using Machine Learning  
**Date**: December 2026  
**Document Status**: AUDITED (SYNTHETIC DATASETS REMOVED)

---

## Executive Summary

Following a strict data-provenance audit, the previously included 100,015-record "Healthcare EHR" dataset (`diabetes_prediction_100k.csv`) was identified as synthetically generated using random distributions and was **permanently removed** from the project along with all derived splits, models, and metrics.

The **only genuine diabetes dataset** present in this repository is the **Pima Indians Diabetes Dataset** ($N = 768$ records, UCI/NIDDK). All primary diabetes model training, evaluation, API inference, and reporting now rely exclusively on this genuine dataset.

---

## Genuine Dataset Specification

| Attribute | Value |
| :--- | :--- |
| **Dataset Name** | Pima Indians Diabetes Dataset |
| **Source / Provenance** | UCI Machine Learning Repository / NIDDK (Genuine Clinical Cohort) |
| **Record Count ($N$)** | **768** (0 duplicate rows) |
| **Class Distribution** | 500 Non-Diabetic (65.10%), 268 Diabetic (34.90%) |
| **Majority-Class Baseline** | 65.10% overall (64.94% on 154-record holdout test split) |
| **Population Scope** | 100% Female, Pima Indian heritage, Age 21–81 years |
| **Predictor Features (8)** | `Pregnancies`, `Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, `BMI`, `DiabetesPedigreeFunction`, `Age` |
| **Target Column** | `Outcome` (`0`: Non-Diabetic, `1`: Diabetic) |
| **Missing-Value Encoding** | Zero values in `Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, `BMI` treated as missing (`NaN`) and median-imputed inside CV/training folds |
| **File Path** | `ml/datasets/diabetes.csv` (verified copy: `data/benchmark/pima_indians_diabetes.csv`) |

---

## Known Limitations of the Pima Indians Dataset

1. **Small Sample Size ($N = 768$)**: With 614 training rows and 154 holdout test rows, statistical power is limited—especially for subgroup analyses.
2. **Demographic Restriction**: The cohort consists exclusively of adult females of Pima Indian heritage (aged 21–81). Model estimates may not generalize to male patients, pediatric populations, or other ethnic/geographic populations.
3. **Zero-Encoded Missingness**: Nearly half of `Insulin` measurements (~48.7%) and ~29.6% of `SkinThickness` measurements are recorded as `0` and require imputation.
4. **No Independent External Cohort**: Because no other genuine, verified diabetes dataset is currently present in the repository, cross-population external validation remains pending.
