"""Add header-only monitoring sessions, workers and idempotent flows."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = 'w7_0001'
down_revision = 'w6_0001'
branch_labels = depends_on = None


def upgrade():
    op.create_table('capture_workers', sa.Column('id', pg.UUID(as_uuid=True), primary_key=True),
                    sa.Column('user_id', pg.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
                    sa.Column('name', sa.String(80), nullable=False), sa.Column('interfaces', pg.JSONB(), nullable=False),
                    sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_capture_workers_user_id', 'capture_workers', ['user_id'])
    op.create_table('capture_sessions', sa.Column('id', pg.UUID(as_uuid=True), primary_key=True),
                    sa.Column('user_id', pg.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
                    sa.Column('worker_id', pg.UUID(as_uuid=True), sa.ForeignKey('capture_workers.id')),
                    sa.Column('kind', sa.String(12), nullable=False), sa.Column('source', sa.String(160), nullable=False),
                    sa.Column('dataset', sa.String(32), nullable=False), sa.Column('status', sa.String(24), nullable=False),
                    sa.Column('configuration', pg.JSONB(), nullable=False), sa.Column('statistics', pg.JSONB(), nullable=False),
                    sa.Column('error_code', sa.String(80)), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('started_at', sa.DateTime(timezone=True)), sa.Column('ended_at', sa.DateTime(timezone=True)),
                    sa.CheckConstraint("kind IN ('live','pcap')", name='capture_kind'),
                    sa.CheckConstraint("status IN ('uploaded','pending','running','stopping','completed','stopped','failed','interrupted')", name='capture_state'))
    for column in ['user_id', 'status', 'created_at']:
        op.create_index('ix_capture_sessions_'+column, 'capture_sessions', [column])
    op.create_index('ix_one_active_capture', 'capture_sessions', [sa.text('(1)')], unique=True,
                    postgresql_where=sa.text("status IN ('pending','running','stopping')"))
    op.create_table('capture_flows', sa.Column('id', pg.UUID(as_uuid=True), primary_key=True),
                    sa.Column('session_id', pg.UUID(as_uuid=True), sa.ForeignKey('capture_sessions.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('sequence', sa.Integer(), nullable=False), sa.Column('native_features', pg.JSONB(), nullable=False),
                    sa.Column('content_sha256', sa.String(64), nullable=False), sa.Column('processing_status', sa.String(40), nullable=False),
                    sa.Column('reason', sa.String(600), nullable=False),
                    sa.Column('detection_id', pg.UUID(as_uuid=True), sa.ForeignKey('detections.id'), unique=True),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint('session_id', 'sequence', name='unique_capture_flow_sequence'),
                    sa.CheckConstraint('sequence > 0', name='positive_flow_sequence'))
    op.create_index('ix_capture_flows_session_id', 'capture_flows', ['session_id'])


def downgrade():
    op.drop_table('capture_flows')
    op.drop_table('capture_sessions')
    op.drop_table('capture_workers')
