from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, StrictInt, field_validator

Dataset = Literal['cicids2017', 'cse_cic_ids2018', 'unsw_nb15']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class SourceMetadata(StrictModel):
    source_ip: IPvAnyAddress | None = None
    destination_ip: IPvAnyAddress | None = None
    protocol: str | None = Field(default=None, max_length=32)
    sensor: str | None = Field(default=None, max_length=128)


class FlowRecord(StrictModel):
    features: dict[str, Any]
    metadata: SourceMetadata = Field(default_factory=SourceMetadata)
    ground_truth: StrictInt | None = Field(default=None, ge=0, le=1, description='Optional submitted reference label, separate from predictors; not independently verified.')


class PredictionRequest(FlowRecord):
    dataset: Dataset


class BatchRequest(StrictModel):
    dataset: Dataset
    records: list[Any] = Field(min_length=1, max_length=256, description='Invalid rows are rejected individually; configured application limit also applies.')


class LoginRequest(StrictModel):
    username: str = Field(min_length=3, max_length=64, pattern=r'^[a-zA-Z0-9_.-]+$')
    password: str = Field(min_length=1, max_length=256)

    @field_validator('username')
    @classmethod
    def normalized(cls, value):
        return value.lower()


class AcknowledgeRequest(StrictModel):
    acknowledged: bool
