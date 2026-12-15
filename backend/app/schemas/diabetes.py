from datetime import datetime
import math
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class FeatureContributionItem(BaseModel):
    feature: str
    feature_name: Optional[str] = None
    actual_value: Optional[float] = None
    shap_contribution: float
    direction: str
    relative_contribution_pct: float


class DiabetesPredictResponse(BaseModel):
    id: Optional[int] = Field(default=None, description="Persisted prediction record ID")
    prediction: int = Field(..., description="Binary classification (0 = Negative, 1 = Positive at decision threshold)")
    probability: float = Field(..., description="Calibrated risk probability (0.0 to 1.0)")
    risk: Optional[str] = Field(default=None, description="Risk label")
    risk_category: str = Field(..., description="Categorical risk stratification (Low, Moderate, High)")
    threshold: float = Field(..., description="Selected decision threshold")
    decision_threshold: Optional[float] = Field(default=None, description="Selected decision threshold alias")
    model: Optional[str] = Field(default=None, description="Trained PIMA model name")
    model_version: str = Field(..., description="PIMA model artifact version")
    shap_available: Optional[bool] = Field(default=None, description="Whether SHAP feature explanations succeeded")
    top_contributing_features: List[FeatureContributionItem] = Field(
        default_factory=list,
        description="Instance SHAP feature contributions",
    )
    disclaimer: str = Field(..., description="Clinical non-diagnostic decision-support disclaimer")


class DiabetesPredictionRequest(BaseModel):
    pregnancies: int = Field(..., ge=0, le=25, description="Number of pregnancies")
    glucose: float = Field(..., ge=0, le=500, description="Plasma glucose concentration (mg/dL)")
    blood_pressure: float = Field(..., ge=0, le=250, description="Diastolic blood pressure (mm Hg)")
    skin_thickness: float = Field(..., ge=0, le=150, description="Triceps skin fold thickness (mm)")
    insulin: float = Field(..., ge=0, le=1200, description="2-Hour serum insulin (mu U/ml)")
    bmi: float = Field(..., ge=0, le=120, description="Body mass index (kg/m^2)")
    diabetes_pedigree_function: float = Field(..., ge=0.0, le=5.0, description="Diabetes pedigree function score")
    age: int = Field(..., ge=1, le=120, description="Age in years")

    @field_validator("pregnancies", "age")
    @classmethod
    def validate_non_negative_ints(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Value cannot be negative")
        return v

    @field_validator("glucose", "blood_pressure", "skin_thickness", "insulin", "bmi", "diabetes_pedigree_function")
    @classmethod
    def validate_finite_non_negative_floats(cls, v: float, info) -> float:
        if math.isnan(v) or math.isinf(v):
            raise ValueError(f"Feature '{info.field_name}' must be a finite numeric value")
        if v < 0:
            raise ValueError("Value cannot be negative")
        return v


class DiabetesPredictionResponse(BaseModel):
    id: Optional[int] = None
    prediction: int
    risk: str
    probability: float
    model: str
    pregnancies: Optional[int] = None
    glucose: Optional[float] = None
    blood_pressure: Optional[float] = None
    skin_thickness: Optional[float] = None
    insulin: Optional[float] = None
    bmi: Optional[float] = None
    diabetes_pedigree_function: Optional[float] = None
    age: Optional[int] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
