"""Public OpenAPI response contracts; no stored traffic or credentials in examples."""
from datetime import datetime
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any = None


class ErrorOutput(BaseModel):
    error: ErrorDetail


ERROR_RESPONSES = {status: {'model': ErrorOutput, 'description': description} for status, description in {
    401: 'Missing, expired, invalid or revoked authentication.',
    404: 'Requested record was not found.',
    409: 'A matching verified explanation is unavailable.',
    413: 'Configured request/batch size limit exceeded.',
    422: 'Invalid request, exact feature schema, numeric/category values or CSV format.',
    429: 'Login throttle or bounded inference/explanation service is busy.',
    500: 'Sanitized internal failure.',
    503: 'Database, actual model or inference is unavailable; no fabricated result.'}.items()}


class DetectionOutput(BaseModel):
    model_config = ConfigDict(extra='allow')
    id: UUID
    traffic_id: UUID
    batch_id: UUID
    dataset: str
    created_at: datetime
    model_version_id: str
    strategy: str
    selected_configuration: dict[str, Any]
    final_decision: int = Field(description='0 benign; 1 suspicious under the saved rule, not verified malicious activity.')
    event_type: str
    score: float
    boundary: float
    score_semantics: str
    rf_probability: float = Field(description='Uncalibrated malicious-class probability from the actual RF binary model.')
    xgb_probability: float
    rf_prediction: int
    xgb_prediction: int
    ae_error: float
    ae_threshold: float
    ae_prediction: int
    anomaly_ratio: float = Field(description='Reconstruction error / frozen threshold; no AE attack category.')
    rf_category: str
    xgb_category: str
    inference_seconds: float = Field(description='Batch prediction cost / accepted rows; excludes DB/HTTP/SHAP/model loading.')
    batch_inference_seconds: float
    explanation_available: bool
    metadata: dict[str, Any]
    ground_truth: int | None
    features: dict[str, Any] | None = None
    category_outputs: dict[str, Any] | None = None


class BatchOutput(BaseModel):
    batch_id: UUID
    received: int
    accepted: int
    rejected: int
    errors: list[dict[str, Any]] = Field(description='One-based CSV data-row/JSON record errors; no raw feature values echoed.')
    detections: list[DetectionOutput]
