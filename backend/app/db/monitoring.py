"""Monitoring records retain metadata, never packet bytes or authentication tokens."""
import uuid
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, CheckConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from .models import Base, now


class CaptureWorker(Base):
    __tablename__ = 'capture_workers'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id'), index=True)
    name: Mapped[str] = mapped_column(String(80))
    interfaces: Mapped[list] = mapped_column(JSONB)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class CaptureSession(Base):
    __tablename__ = 'capture_sessions'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id'), index=True)
    worker_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('capture_workers.id'))
    kind: Mapped[str] = mapped_column(String(12))
    source: Mapped[str] = mapped_column(String(160))
    dataset: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(24), default='uploaded', index=True)
    configuration: Mapped[dict] = mapped_column(JSONB)
    statistics: Mapped[dict] = mapped_column(JSONB, default=dict)
    error_code: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("kind IN ('live','pcap')", name='capture_kind'),
        CheckConstraint("status IN ('uploaded','pending','running','stopping','completed','stopped','failed','interrupted')", name='capture_state'),
        Index('ix_one_active_capture', text('(1)'), unique=True,
              postgresql_where=text("status IN ('pending','running','stopping')")),
    )


class CaptureFlow(Base):
    __tablename__ = 'capture_flows'
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('capture_sessions.id', ondelete='CASCADE'), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    native_features: Mapped[dict] = mapped_column(JSONB)
    content_sha256: Mapped[str] = mapped_column(String(64))
    processing_status: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(String(600))
    detection_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('detections.id'), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    __table_args__ = (UniqueConstraint('session_id', 'sequence', name='unique_capture_flow_sequence'),
                      CheckConstraint('sequence > 0', name='positive_flow_sequence'))
