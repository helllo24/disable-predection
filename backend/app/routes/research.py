import json
import os
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/research", tags=["Research & Model Validation"])

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
EVAL_DIR = os.path.join(PROJECT_ROOT, "ml", "evaluation")

PATH_PIMA_EVAL = os.path.join(EVAL_DIR, "pima_evaluation_results.json")
PATH_EXT_VAL = os.path.join(EVAL_DIR, "external_validation_results.json")


def read_json_file(file_path: str):
    if not os.path.exists(file_path):
        return None
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        print(f"[Research Route Warning] Failed to read {file_path}: {exc}")
        return None


def _require_pima_eval():
    data = read_json_file(PATH_PIMA_EVAL)
    if not data:
        raise HTTPException(
            status_code=500,
            detail=(
                "PIMA evaluation results not found. Run "
                "ml/training/train_pima_model.py first."
            ),
        )
    return data


@router.get("/dashboard")
def get_research_dashboard_data():
    """
    Returns genuine Pima Indians Diabetes (N=768) dataset statistics,
    training-only CV algorithm comparisons, untouched holdout test metrics (N=154),
    majority-class baseline comparison, feature importance, subgroup audit, and limitations.
    """
    pima_eval = _require_pima_eval()
    ext_val = read_json_file(PATH_EXT_VAL)

    dataset = pima_eval["dataset"]
    holdout = pima_eval["holdout_test_evaluation"]
    selected = pima_eval["selected_model"]

    return {
        "dataset": dataset,
        "model_comparison": pima_eval.get("model_comparison_cv", []),
        "selected_model": selected,
        "holdout_test": holdout,
        "external_validation": {
            "context_label": "External Validation",
            "status": (
                ext_val.get("metadata", {}).get("external_validation_status", "PENDING_GENUINE_DATASET")
                if ext_val
                else "PENDING_GENUINE_DATASET"
            ),
            "audit_note": (
                "All synthetic datasets have been permanently removed from this project. "
                "No independent external clinical cohort is currently integrated; "
                "generalizability beyond the 768-record female Pima cohort remains unverified."
            ),
            "external_metrics": None,
        },
        "subgroup_analysis": pima_eval.get("subgroup_analysis", []),
        "feature_importance": pima_eval.get("feature_importance", []),
        "limitations": pima_eval.get("limitations", []),
    }


@router.get("/external-validation")
def get_external_validation_summary():
    pima_eval = _require_pima_eval()
    ext_val = read_json_file(PATH_EXT_VAL)
    if ext_val and "models" in ext_val:
        return ext_val

    return {
        "metadata": {
            "dataset_name": pima_eval["dataset"]["dataset_name"],
            "pima_samples": pima_eval["dataset"]["total_record_count"],
            "external_validation_status": "PENDING_GENUINE_DATASET",
            "provenance_audit_notice": (
                "Only genuine Pima Indians Diabetes data (N=768) is used. "
                "External cohort validation is pending a genuine independent dataset."
            ),
        },
        "holdout_test": pima_eval["holdout_test_evaluation"],
    }


@router.get("/fairness-analysis")
def get_fairness_analysis():
    pima_eval = _require_pima_eval()
    return {
        "dataset": pima_eval["dataset"]["dataset_name"],
        "cohort_note": pima_eval["dataset"]["provenance"],
        "subgroups": pima_eval.get("subgroup_analysis", []),
    }


@router.get("/calibration")
def get_calibration_metrics():
    pima_eval = _require_pima_eval()
    holdout = pima_eval["holdout_test_evaluation"]
    return {
        "selected_model": pima_eval["selected_model"],
        "test_records": holdout["test_records"],
        "brier_score": holdout["brier_score"],
        "calibration_curve": holdout["calibration_curve"],
    }


@router.get("/shap-stability")
def get_shap_stability():
    pima_eval = _require_pima_eval()
    rankings = pima_eval.get("feature_importance", [])
    return {
        "primary_model": pima_eval["selected_model"]["algorithm"],
        "rankings": rankings,
        "top_predictor": rankings[0]["feature"] if rankings else None,
        "method": "Normalized absolute model coefficients across 5-fold calibrated PIMA estimators + live PermutationExplainer SHAP",
    }


@router.get("/tripod-ai-report")
def get_tripod_ai_report():
    pima_eval = _require_pima_eval()
    return {
        "framework": "TRIPOD+AI Transparency Summary",
        "dataset": pima_eval["dataset"]["dataset_name"],
        "total_records": pima_eval["dataset"]["total_record_count"],
        "external_validation_status": "PENDING_GENUINE_DATASET",
        "limitations": pima_eval.get("limitations", []),
    }
