"""
Genuine Pima Indians Diabetes Model Training & Evaluation Pipeline
===================================================================
Trains and evaluates diabetes risk prediction models using ONLY the genuine
UCI/NIDDK Pima Indians Diabetes dataset (ml/datasets/diabetes.csv, N=768).

Zero synthetic records, zero oversampling, and strict train/test isolation:
1. Replaces medically implausible zeros with NaN (row-wise, zero leakage).
2. Performs an 80/20 stratified train/test split (random_state=42).
3. Compares candidate models via 5x3 Repeated Stratified CV on X_train ONLY.
4. Handles class imbalance via class_weight='balanced' / scale_pos_weight.
5. Applies 5-fold sigmoid probability calibration on X_train ONLY.
6. Evaluates the final selected model ONCE on the untouched holdout X_test.
7. Compares accuracy against the majority-class baseline.
8. Saves model artifacts and genuine evaluation JSONs.
"""

from datetime import datetime, timezone
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import (
    RepeatedStratifiedKFold,
    StratifiedKFold,
    cross_val_predict,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from xgboost import XGBClassifier
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

# --------------------------------------------------
# 1. Paths and Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "ml" / "datasets" / "diabetes.csv"

PIMA_MODEL_DIR = ROOT / "ml" / "models" / "pima"
PIMA_MODEL_DIR.mkdir(parents=True, exist_ok=True)
PIMA_MODEL_PATH = PIMA_MODEL_DIR / "pima_diabetes_model.joblib"

LEGACY_MODEL_PATH = ROOT / "ml" / "models" / "diabetes_model.pkl"
LEGACY_METADATA_PATH = ROOT / "ml" / "models" / "diabetes_model_metadata.json"

EVAL_DIR = ROOT / "ml" / "evaluation"
EVAL_DIR.mkdir(parents=True, exist_ok=True)
PIMA_EVAL_JSON_PATH = EVAL_DIR / "pima_evaluation_results.json"

FEATURES = [
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age",
]

ZERO_MISSING_COLUMNS = [
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
]

TARGET = "Outcome"
RANDOM_STATE = 42
THRESHOLD_GRID = [0.30, 0.35, 0.40, 0.45, 0.50]


def load_pima_dataset(dataset_path: Path = DATA_PATH):
    """Load and validate the genuine 768-record Pima Indians Diabetes dataset."""
    if not dataset_path.exists():
        raise FileNotFoundError(f"PIMA dataset not found: {dataset_path}")

    df = pd.read_csv(dataset_path)
    required_columns = FEATURES + [TARGET]
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    df = df[required_columns].copy()
    for col in required_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=[TARGET])

    if not set(df[TARGET].unique()).issubset({0, 1}):
        raise ValueError("Outcome must contain only binary values 0 and 1.")

    X = df[FEATURES].copy()
    y = df[TARGET].astype(int)

    # Zero measurements in these clinical fields represent missing values in Pima data.
    X[ZERO_MISSING_COLUMNS] = X[ZERO_MISSING_COLUMNS].replace(0, np.nan)
    return df, X, y


def build_candidate_pipelines(scale_pos_weight: float):
    """Build leakage-free sklearn pipelines with imbalance handling."""
    candidates = {
        "Logistic Regression (Balanced)": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(
                max_iter=2000,
                class_weight="balanced",
                random_state=RANDOM_STATE,
            )),
        ]),
        "Random Forest (Balanced)": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", RandomForestClassifier(
                n_estimators=300,
                max_depth=6,
                min_samples_leaf=5,
                class_weight="balanced",
                random_state=RANDOM_STATE,
                n_jobs=1,
            )),
        ]),
        "HistGradientBoosting (Balanced)": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", HistGradientBoostingClassifier(
                learning_rate=0.04,
                max_iter=100,
                max_leaf_nodes=15,
                min_samples_leaf=15,
                l2_regularization=2.0,
                class_weight="balanced",
                random_state=RANDOM_STATE,
            )),
        ]),
    }

    if HAS_XGBOOST:
        candidates["XGBoost (Balanced)"] = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", XGBClassifier(
                n_estimators=120,
                max_depth=3,
                learning_rate=0.04,
                subsample=0.85,
                colsample_bytree=0.85,
                reg_lambda=3.0,
                scale_pos_weight=scale_pos_weight,
                eval_metric="logloss",
                random_state=RANDOM_STATE,
                n_jobs=1,
            )),
        ])

    return candidates


def compute_calibration_summary(y_true, y_prob, n_bins=8):
    """Compute calibration curve bins and linear slope/intercept."""
    prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=n_bins, strategy="uniform")
    if len(prob_pred) > 1 and np.ptp(prob_pred) > 0:
        slope, intercept = np.polyfit(prob_pred, prob_true, 1)
    else:
        slope, intercept = 1.0, 0.0
    return {
        "prob_true": np.round(prob_true, 4).tolist(),
        "prob_pred": np.round(prob_pred, 4).tolist(),
        "calibration_slope": round(float(slope), 4),
        "calibration_intercept": round(float(intercept), 4),
    }


def extract_feature_importance(calibrated_model, X_train, feature_names):
    """Compute normalized global feature importance across CV estimators."""
    importances = np.zeros(len(feature_names), dtype=float)
    valid_folds = 0

    for cal_clf in calibrated_model.calibrated_classifiers_:
        est = cal_clf.estimator
        clf = est.named_steps.get("classifier") if hasattr(est, "named_steps") else est
        if hasattr(clf, "coef_"):
            importances += np.abs(clf.coef_[0])
            valid_folds += 1
        elif hasattr(clf, "feature_importances_"):
            importances += np.asarray(clf.feature_importances_, dtype=float)
            valid_folds += 1

    if valid_folds > 0:
        importances /= valid_folds
    total = float(np.sum(importances))
    if total > 0:
        importances = importances / total

    ranked = sorted(
        [
            {"feature": f, "importance": round(float(imp), 4)}
            for f, imp in zip(feature_names, importances)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )
    return ranked


def train_and_evaluate():
    print("=" * 70)
    print("GENUINE PIMA INDIANS DIABETES MODEL TRAINING & EVALUATION")
    print("=" * 70)

    df, X, y = load_pima_dataset(DATA_PATH)
    total_records = int(len(df))
    neg_total = int((y == 0).sum())
    pos_total = int((y == 1).sum())
    dup_count = int(df.duplicated().sum())

    print(f"Dataset: {DATA_PATH}")
    print(f"Total records: {total_records} | Non-Diabetic (0): {neg_total} ({neg_total/total_records*100:.2f}%) | Diabetic (1): {pos_total} ({pos_total/total_records*100:.2f}%) | Duplicates: {dup_count}")

    # --------------------------------------------------
    # 2. Stratified 80/20 Train/Test Split
    # --------------------------------------------------
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=RANDOM_STATE, stratify=y
    )

    train_neg = int((y_train == 0).sum())
    train_pos = int((y_train == 1).sum())
    test_neg = int((y_test == 0).sum())
    test_pos = int((y_test == 1).sum())
    scale_pos_weight = train_neg / train_pos

    print(f"Training records: {len(X_train)} (Non-Diabetic={train_neg}, Diabetic={train_pos})")
    print(f"Testing records:  {len(X_test)} (Non-Diabetic={test_neg}, Diabetic={test_pos})")

    # --------------------------------------------------
    # 3. Cross-Validation on TRAINING Set Only
    # --------------------------------------------------
    candidates = build_candidate_pipelines(scale_pos_weight)
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=RANDOM_STATE)
    scoring = {
        "roc_auc": "roc_auc",
        "accuracy": "accuracy",
        "precision": "precision",
        "recall": "recall",
        "f1": "f1",
        "neg_brier_score": "neg_brier_score",
    }

    cv_summary = []
    print("\n--- 5x3 Repeated Stratified Cross-Validation (Training Split Only) ---")
    for name, pipeline in candidates.items():
        scores = cross_validate(
            pipeline, X_train, y_train, cv=cv, scoring=scoring, n_jobs=1, error_score="raise"
        )
        row = {
            "algorithm": name,
            "cv_roc_auc_mean": round(float(scores["test_roc_auc"].mean()), 4),
            "cv_roc_auc_std": round(float(scores["test_roc_auc"].std(ddof=1)), 4),
            "cv_accuracy_mean": round(float(scores["test_accuracy"].mean()), 4),
            "cv_precision_mean": round(float(scores["test_precision"].mean()), 4),
            "cv_recall_mean": round(float(scores["test_recall"].mean()), 4),
            "cv_f1_mean": round(float(scores["test_f1"].mean()), 4),
            "cv_brier_mean": round(float(-scores["test_neg_brier_score"].mean()), 4),
        }
        cv_summary.append(row)
        print(
            f"{name:32s} | ROC-AUC={row['cv_roc_auc_mean']:.4f} (+/-{row['cv_roc_auc_std']:.4f}) "
            f"| Acc={row['cv_accuracy_mean']:.4f} | Prec={row['cv_precision_mean']:.4f} "
            f"| Rec={row['cv_recall_mean']:.4f} | F1={row['cv_f1_mean']:.4f}"
        )

    cv_summary.sort(key=lambda r: (r["cv_roc_auc_mean"], r["cv_f1_mean"]), reverse=True)
    best_name = cv_summary[0]["algorithm"]
    best_pipeline = candidates[best_name]
    print(f"\nSelected Optimal Model (by Training CV ROC-AUC): {best_name}")

    # --------------------------------------------------
    # 4. Calibrate & Fit on TRAINING Set Only (Zero Test Leakage)
    # --------------------------------------------------
    cal_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    calibrated_model = CalibratedClassifierCV(
        estimator=best_pipeline,
        method="sigmoid",
        cv=cal_cv,
    )
    calibrated_model.fit(X_train, y_train)

    # Also compute out-of-fold CV calibrated probabilities on training set ONLY
    # to select the decision threshold for class imbalance without touching X_test.
    oof_probs_train = cross_val_predict(
        calibrated_model, X_train, y_train, cv=cal_cv, method="predict_proba"
    )[:, 1]

    best_threshold = 0.35
    best_oof_f1 = -1.0
    print("\n--- Threshold Selection on Training OOF Calibrated Probabilities ---")
    for cand_t in THRESHOLD_GRID:
        oof_preds = (oof_probs_train >= cand_t).astype(int)
        oof_f1 = float(f1_score(y_train, oof_preds, zero_division=0))
        oof_rec = float(recall_score(y_train, oof_preds, zero_division=0))
        oof_acc = float(accuracy_score(y_train, oof_preds))
        print(f"  Threshold={cand_t:.2f} | OOF Acc={oof_acc:.4f} | OOF Recall={oof_rec:.4f} | OOF F1={oof_f1:.4f}")
        if oof_f1 > best_oof_f1:
            best_oof_f1 = oof_f1
            best_threshold = cand_t

    print(f"Selected Decision Threshold (max Training OOF F1): {best_threshold:.2f}")

    # --------------------------------------------------
    # 5. Evaluate ONCE on Untouched Holdout Test Set
    # --------------------------------------------------
    positive_idx = list(calibrated_model.classes_).index(1)
    test_probs = calibrated_model.predict_proba(X_test)[:, positive_idx]
    test_preds = (test_probs >= best_threshold).astype(int)

    # Majority-class baseline fitted on X_train, evaluated on X_test
    majority_baseline = DummyClassifier(strategy="most_frequent")
    majority_baseline.fit(X_train, y_train)
    baseline_preds = majority_baseline.predict(X_test)
    baseline_acc = float(accuracy_score(y_test, baseline_preds))

    acc = float(accuracy_score(y_test, test_preds))
    prec = float(precision_score(y_test, test_preds, zero_division=0))
    rec = float(recall_score(y_test, test_preds, zero_division=0))
    f1 = float(f1_score(y_test, test_preds, zero_division=0))
    roc_auc = float(roc_auc_score(y_test, test_probs))
    pr_auc = float(average_precision_score(y_test, test_probs))
    brier = float(brier_score_loss(y_test, test_probs))
    cm = confusion_matrix(y_test, test_preds, labels=[0, 1])
    tn, fp, fn, tp = [int(v) for v in cm.ravel()]
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    npv = float(tn / (tn + fn)) if (tn + fn) > 0 else 0.0
    cls_report_text = classification_report(
        y_test, test_preds, target_names=["Non-Diabetic (0)", "Diabetic (1)"], zero_division=0
    )
    cls_report_dict = classification_report(
        y_test, test_preds, target_names=["Non-Diabetic (0)", "Diabetic (1)"], output_dict=True, zero_division=0
    )

    print("\n" + "=" * 70)
    print("UNTOUCHED HOLDOUT TEST SET EVALUATION (N=154)")
    print("=" * 70)
    print(f"Majority-Class Baseline Accuracy (always predict 0): {baseline_acc:.4f} ({baseline_acc*100:.2f}%)")
    print(f"Retrained Model Accuracy:                            {acc:.4f} ({acc*100:.2f}%)  [+{(acc-baseline_acc)*100:.2f}% over baseline]")
    print(f"Precision (PPV):                                     {prec:.4f}")
    print(f"Recall (Sensitivity):                                {rec:.4f}")
    print(f"Specificity:                                         {spec:.4f}")
    print(f"F1-Score:                                            {f1:.4f}")
    print(f"ROC-AUC:                                             {roc_auc:.4f}")
    print(f"PR-AUC:                                              {pr_auc:.4f}")
    print(f"Brier Score:                                         {brier:.4f}")
    print(f"\nConfusion Matrix (rows=Actual [0,1], cols=Predicted [0,1]):\n{cm}")
    print(f"\nClassification Report:\n{cls_report_text}")

    # Curves & calibration
    fpr_arr, tpr_arr, _ = roc_curve(y_test, test_probs)
    p_arr, r_arr, _ = precision_recall_curve(y_test, test_probs)
    calib_summary = compute_calibration_summary(y_test, test_probs)
    feature_importance = extract_feature_importance(calibrated_model, X_train, FEATURES)

    # Age-subgroup metrics on holdout test set (remember Pima is 100% female, age >= 21)
    test_ages = X_test["Age"].to_numpy()
    subgroups = []
    for label, mask in [
        ("Age < 30 (Younger Adult Females)", test_ages < 30),
        ("Age 30-49 (Middle-Aged Females)", (test_ages >= 30) & (test_ages < 50)),
        ("Age >= 50 (Older Adult Females)", test_ages >= 50),
    ]:
        n_sg = int(np.sum(mask))
        if n_sg > 0 and len(np.unique(y_test.to_numpy()[mask])) == 2:
            yt_sg = y_test.to_numpy()[mask]
            yp_sg = test_probs[mask]
            ypred_sg = test_preds[mask]
            tn_s, fp_s, fn_s, tp_s = [int(v) for v in confusion_matrix(yt_sg, ypred_sg, labels=[0, 1]).ravel()]
            subgroups.append({
                "subgroup": label,
                "n_records": n_sg,
                "positive_prevalence_pct": round(float(yt_sg.mean() * 100), 2),
                "accuracy": round(float(accuracy_score(yt_sg, ypred_sg)), 4),
                "sensitivity_recall": round(float(recall_score(yt_sg, ypred_sg, zero_division=0)), 4),
                "specificity": round(float(tn_s / (tn_s + fp_s)) if (tn_s + fp_s) > 0 else 0.0, 4),
                "precision_ppv": round(float(precision_score(yt_sg, ypred_sg, zero_division=0)), 4),
                "roc_auc": round(float(roc_auc_score(yt_sg, yp_sg)), 4),
            })

    # --------------------------------------------------
    # 6. Save Artifacts & Metadata
    # --------------------------------------------------
    artifact = {
        "model": calibrated_model,
        "algorithm": best_name,
        "features": FEATURES,
        "zero_missing_columns": ZERO_MISSING_COLUMNS,
        "target": TARGET,
        "dataset": "Pima Indians Diabetes Dataset (UCI/NIDDK)",
        "decision_threshold": best_threshold,
        "metrics": {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "specificity": round(spec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
            "pr_auc": round(pr_auc, 4),
            "brier_score": round(brier, 4),
            "majority_baseline_accuracy": round(baseline_acc, 4),
        },
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(artifact, PIMA_MODEL_PATH)
    joblib.dump(calibrated_model, LEGACY_MODEL_PATH)

    # Also save model comparison metadata for legacy audit/evaluation tools
    all_evals_for_legacy = {}
    for row in cv_summary:
        # Clean short display name
        short_name = row["algorithm"].replace(" (Balanced)", "")
        all_evals_for_legacy[short_name] = {
            "accuracy": row["cv_accuracy_mean"],
            "precision": row["cv_precision_mean"],
            "recall": row["cv_recall_mean"],
            "f1": row["cv_f1_mean"],
            "roc_auc": row["cv_roc_auc_mean"],
            "eval_scope": "5x3 Repeated Stratified CV on Training Set (n=614)",
        }

    legacy_metadata = {
        "selected_model": best_name,
        "calibration_method": "Sigmoid (5-fold CV on training split)",
        "selected_model_file": "ml/models/pima/pima_diabetes_model.joblib",
        "legacy_model_file": "ml/models/diabetes_model.pkl",
        "training_timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "name": "Pima Indians Diabetes Dataset (UCI/NIDDK)",
            "total_samples": total_records,
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "non_diabetic_count": neg_total,
            "diabetic_count": pos_total,
            "features": FEATURES,
            "target": "Outcome (0=Non-Diabetic, 1=Diabetic)",
        },
        "majority_class_baseline": {
            "full_dataset_majority_pct": round(neg_total / total_records * 100, 2),
            "test_baseline_accuracy": round(baseline_acc, 4),
        },
        "holdout_test_metrics": {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "specificity": round(spec, 4),
            "f1": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
            "pr_auc": round(pr_auc, 4),
            "brier_score": round(brier, 4),
            "confusion_matrix": cm.tolist(),
            "decision_threshold": best_threshold,
        },
        "all_model_evaluations": all_evals_for_legacy,
        "feature_importances": {item["feature"]: item["importance"] for item in feature_importance},
        "preprocessing_info": {
            "imputation": "SimpleImputer(strategy='median') fitted per training fold",
            "scaling": "StandardScaler() fitted per training fold",
            "class_imbalance": "class_weight='balanced' / scale_pos_weight (no synthetic oversampling)",
            "handled_zero_features": ZERO_MISSING_COLUMNS,
        },
    }
    with open(LEGACY_METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(legacy_metadata, f, indent=2)

    pima_eval_payload = {
        "dataset": {
            "dataset_name": "Pima Indians Diabetes Dataset (UCI / NIDDK)",
            "provenance": "Genuine clinical cohort (100% Female, Pima Indian heritage, Age >= 21)",
            "total_record_count": total_records,
            "train_count": int(len(X_train)),
            "test_count": int(len(X_test)),
            "feature_count": len(FEATURES),
            "features": FEATURES,
            "duplicate_rows": dup_count,
            "class_distribution": {
                "negative_count": neg_total,
                "positive_count": pos_total,
                "negative_pct": round(neg_total / total_records * 100, 2),
                "positive_pct": round(pos_total / total_records * 100, 2),
            },
            "split_distribution": {
                "train": {"total": int(len(X_train)), "negative": train_neg, "positive": train_pos},
                "test": {"total": int(len(X_test)), "negative": test_neg, "positive": test_pos},
            },
            "age_summary": {
                "mean_age": round(float(df["Age"].mean()), 1),
                "median_age": round(float(df["Age"].median()), 1),
                "min_age": int(df["Age"].min()),
                "max_age": int(df["Age"].max()),
            },
        },
        "model_comparison_cv": cv_summary,
        "selected_model": {
            "algorithm": best_name,
            "calibration_method": "Sigmoid (5-fold CV on training split)",
            "decision_threshold": best_threshold,
        },
        "holdout_test_evaluation": {
            "test_records": int(len(X_test)),
            "majority_baseline_accuracy": round(baseline_acc, 4),
            "accuracy": round(acc, 4),
            "accuracy_lift_over_baseline": round(acc - baseline_acc, 4),
            "precision_ppv": round(prec, 4),
            "sensitivity_recall": round(rec, 4),
            "specificity": round(spec, 4),
            "npv": round(npv, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
            "pr_auc": round(pr_auc, 4),
            "brier_score": round(brier, 4),
            "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
            "classification_report_text": cls_report_text,
            "classification_report": cls_report_dict,
            "roc_curve": {
                "fpr": np.round(fpr_arr, 4).tolist(),
                "tpr": np.round(tpr_arr, 4).tolist(),
            },
            "pr_curve": {
                "precision": np.round(p_arr, 4).tolist(),
                "recall": np.round(r_arr, 4).tolist(),
            },
            "calibration_curve": calib_summary,
        },
        "feature_importance": feature_importance,
        "subgroup_analysis": subgroups,
        "limitations": [
            "Small sample size (N=768 total, 614 train / 154 test) limits statistical power for deep subgroup stratification.",
            "Demographic restriction: 100% female Pima Indian heritage cohort aged 21-81; does not represent male patients, pediatric populations, or diverse global ethnicities.",
            "High rate of missing clinical values encoded as 0 (especially Serum Insulin: ~48.7% missing, SkinThickness: ~29.6% missing), requiring median imputation.",
            "No external independent clinical validation cohort is currently integrated; clinical generalizability outside this cohort is unverified.",
        ],
    }
    with open(PIMA_EVAL_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(pima_eval_payload, f, indent=2)

    print(f"\nSaved PIMA model artifact: {PIMA_MODEL_PATH}")
    print(f"Saved legacy model artifact: {LEGACY_MODEL_PATH}")
    print(f"Saved legacy metadata: {LEGACY_METADATA_PATH}")
    print(f"Saved evaluation JSON: {PIMA_EVAL_JSON_PATH}")


if __name__ == "__main__":
    train_and_evaluate()
