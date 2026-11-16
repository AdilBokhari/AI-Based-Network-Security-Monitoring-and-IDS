from datetime import datetime, timezone
import uuid
from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuthSession(Base):
    __tablename__ = 'auth_sessions'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    token_digest: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ModelVersion(Base):
    __tablename__ = 'model_versions'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    dataset: Mapped[str] = mapped_column(String(32), index=True)
    protocol: Mapped[str] = mapped_column(String(80))
    selected_strategy: Mapped[dict] = mapped_column(JSONB)
    components: Mapped[dict] = mapped_column(JSONB)
    feature_schema: Mapped[dict] = mapped_column(JSONB)
    threshold: Mapped[float] = mapped_column(Float)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SubmissionBatch(Base):
    __tablename__ = 'submission_batches'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id'))
    dataset: Mapped[str] = mapped_column(String(32))
    source: Mapped[str] = mapped_column(String(12))
    received: Mapped[int] = mapped_column(Integer)
    accepted: Mapped[int] = mapped_column(Integer)
    rejected: Mapped[int] = mapped_column(Integer)
    errors: Mapped[list] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    __table_args__ = (CheckConstraint('received = accepted + rejected', name='batch_counts_match'),)


class TrafficRecord(Base):
    __tablename__ = 'traffic_records'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    batch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('submission_batches.id', ondelete='CASCADE'), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id'), index=True)
    dataset: Mapped[str] = mapped_column(String(32))
    row_number: Mapped[int] = mapped_column(Integer)
    features: Mapped[dict] = mapped_column(JSONB)
    source_metadata: Mapped[dict] = mapped_column(JSONB)
    ground_truth: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (Index('ix_traffic_dataset_created', 'dataset', 'created_at'),
                      CheckConstraint('ground_truth IN (0, 1)', name='valid_ground_truth'),
                      UniqueConstraint('batch_id', 'row_number', name='unique_batch_row'))


class Detection(Base):
    __tablename__ = 'detections'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    traffic_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('traffic_records.id', ondelete='CASCADE'), unique=True)
    model_version_id: Mapped[str] = mapped_column(ForeignKey('model_versions.id'), index=True)
    dataset: Mapped[str] = mapped_column(String(32))
    strategy: Mapped[str] = mapped_column(String(48), index=True)
    final_decision: Mapped[int] = mapped_column(Integer)
    event_type: Mapped[str] = mapped_column(String(64))
    score: Mapped[float] = mapped_column(Float)
    boundary: Mapped[float] = mapped_column(Float)
    score_semantics: Mapped[str] = mapped_column(Text)
    rf_probability: Mapped[float] = mapped_column(Float)
    xgb_probability: Mapped[float] = mapped_column(Float)
    rf_prediction: Mapped[int] = mapped_column(Integer)
    xgb_prediction: Mapped[int] = mapped_column(Integer)
    ae_error: Mapped[float] = mapped_column(Float)
    ae_threshold: Mapped[float] = mapped_column(Float)
    ae_prediction: Mapped[int] = mapped_column(Integer)
    anomaly_ratio: Mapped[float] = mapped_column(Float)
    rf_category: Mapped[str] = mapped_column(String(128), index=True)
    xgb_category: Mapped[str] = mapped_column(String(128))
    category_outputs: Mapped[dict] = mapped_column(JSONB)
    inference_seconds: Mapped[float] = mapped_column(Float)
    batch_inference_seconds: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (Index('ix_detection_dataset_decision_created', 'dataset', 'final_decision', 'created_at'),
                      CheckConstraint('final_decision IN (0,1) AND ae_prediction IN (0,1)', name='binary_detection'),
                      CheckConstraint('rf_probability BETWEEN 0 AND 1 AND xgb_probability BETWEEN 0 AND 1', name='valid_probabilities'))


class Alert(Base):
    __tablename__ = 'alerts'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    detection_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('detections.id', ondelete='CASCADE'), unique=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    alert_type: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('users.id'))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (Index('ix_alert_status_created', 'acknowledged', 'created_at'),
                      CheckConstraint("severity IN ('medium','high')", name='heuristic_severity'),
                      CheckConstraint('(acknowledged AND acknowledged_at IS NOT NULL AND acknowledged_by IS NOT NULL) OR (NOT acknowledged AND acknowledged_at IS NULL AND acknowledged_by IS NULL)', name='acknowledgment_consistency'))


class Explanation(Base):
    __tablename__ = 'explanations'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    detection_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('detections.id', ondelete='CASCADE'))
    family: Mapped[str] = mapped_column(String(24))
    payload: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint('detection_id', 'family', name='unique_detection_explanation'),)
