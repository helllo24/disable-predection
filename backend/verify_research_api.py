import os
import sys

# Ensure app can be imported
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.routes.research import (
    get_research_dashboard_data,
    get_external_validation_summary,
    get_fairness_analysis,
    get_calibration_metrics,
    get_shap_stability,
    get_tripod_ai_report,
)


def test_research_endpoints_direct():
    print("=" * 60)
    print("VERIFYING GENUINE PIMA RESEARCH API FUNCTIONS")
    print("=" * 60)

    dash = get_research_dashboard_data()
    assert dash["dataset"]["total_record_count"] == 768
    assert dash["holdout_test"]["test_records"] == 154
    assert len(dash["model_comparison"]) >= 3
    print("[PASS] get_research_dashboard_data() -> N=768, Test=154")

    val_data = get_external_validation_summary()
    assert "metadata" in val_data
    print("[PASS] get_external_validation_summary()")

    fair_data = get_fairness_analysis()
    assert "subgroups" in fair_data
    print("[PASS] get_fairness_analysis()")

    cal_data = get_calibration_metrics()
    assert "brier_score" in cal_data
    print("[PASS] get_calibration_metrics()")

    shap_data = get_shap_stability()
    assert "rankings" in shap_data and len(shap_data["rankings"]) == 8
    print(f"[PASS] get_shap_stability() -> Top Predictor: {shap_data.get('top_predictor')}")

    tripod_data = get_tripod_ai_report()
    assert tripod_data["total_records"] == 768
    print("[PASS] get_tripod_ai_report()")

    print("\nALL PIMA RESEARCH API FUNCTIONS VERIFIED SUCCESSFULLY!")


if __name__ == "__main__":
    test_research_endpoints_direct()
