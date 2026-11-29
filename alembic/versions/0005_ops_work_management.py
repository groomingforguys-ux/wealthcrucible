"""Add Ops Console work-management tables (P1 data-model foundation)

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-29

New tables:
  - ops_tasks              (desk work management: OPEN/IN_PROGRESS/DONE/CANCELLED)
  - ops_meetings           (client/prospect meetings: IN_PERSON/VIRTUAL)
  - ops_service_requests   (support queue with SLA: KYC_DOCS, NOMINEE_UPDATE, ...)
  - ops_client_notes       (staff notes on client 360)
  - ops_generated_reports  (rendered reports with SHA-256 hash + sharing state)
  - ops_complaints         (SEBI Reg 21 / SCORES complaint register)
  - ops_approvals          (dual-control maker/checker approval queue)
  - ops_interactions       (unified client/lead communication log)
  - ops_incidents          (operational/integration incident tracker)
Altered tables:
  - ops_audit_log          (adds prev_hash, request_id, reason columns)
"""

import sqlalchemy as sa
from sqlalchemy import inspect

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

_OPS_TABLES = (
    "ops_tasks",
    "ops_meetings",
    "ops_service_requests",
    "ops_client_notes",
    "ops_generated_reports",
    "ops_complaints",
    "ops_approvals",
    "ops_interactions",
    "ops_incidents",
)


def _existing_tables() -> set[str]:
    return set(inspect(op.get_bind()).get_table_names())


def _existing_columns(table: str) -> set[str]:
    return {col["name"] for col in inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    existing = _existing_tables()

    if "ops_tasks" not in existing:
        op.create_table(
            "ops_tasks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("task_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("title", sa.String(length=300), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("lead_id", sa.String(length=64), nullable=True),
            sa.Column("assigned_staff_id", sa.String(length=64), nullable=True),
            sa.Column("priority", sa.String(length=16), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="OPEN"),
            sa.Column("source", sa.String(length=32), nullable=False, server_default="DESK"),
            sa.Column("due_date", sa.Date(), nullable=True),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_ops_tasks_task_id", "ops_tasks", ["task_id"])
        op.create_index("ix_ops_tasks_client_id", "ops_tasks", ["client_id"])
        op.create_index("ix_ops_tasks_lead_id", "ops_tasks", ["lead_id"])
        op.create_index("ix_ops_tasks_assigned_staff_id", "ops_tasks", ["assigned_staff_id"])
        op.create_index("ix_ops_task_status_staff", "ops_tasks", ["status", "assigned_staff_id"])
        op.create_index("ix_ops_task_client_created", "ops_tasks", ["client_id", "created_at"])

    if "ops_meetings" not in existing:
        op.create_table(
            "ops_meetings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("meeting_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("lead_id", sa.String(length=64), nullable=True),
            sa.Column("title", sa.String(length=300), nullable=False),
            sa.Column("starts_at", sa.DateTime(), nullable=False),
            sa.Column("mode", sa.String(length=16), nullable=False, server_default="VIRTUAL"),
            sa.Column("location_or_link", sa.String(length=500), nullable=True),
            sa.Column("agenda", sa.Text(), nullable=True),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_ops_meetings_meeting_id", "ops_meetings", ["meeting_id"])
        op.create_index("ix_ops_meetings_client_id", "ops_meetings", ["client_id"])
        op.create_index("ix_ops_meetings_lead_id", "ops_meetings", ["lead_id"])
        op.create_index("ix_ops_meeting_starts", "ops_meetings", ["starts_at"])
        op.create_index("ix_ops_meeting_client_starts", "ops_meetings", ["client_id", "starts_at"])

    if "ops_service_requests" not in existing:
        op.create_table(
            "ops_service_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("request_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("lead_id", sa.String(length=64), nullable=True),
            sa.Column("type", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="OPEN"),
            sa.Column("priority", sa.String(length=16), nullable=False, server_default="MEDIUM"),
            sa.Column("sla_due", sa.DateTime(), nullable=True),
            sa.Column("assigned_staff_id", sa.String(length=64), nullable=True),
            sa.Column("linked_event_id", sa.String(length=64), nullable=True),
            sa.Column("resolution_notes", sa.Text(), nullable=True),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_ops_service_requests_request_id", "ops_service_requests", ["request_id"])
        op.create_index("ix_ops_service_requests_client_id", "ops_service_requests", ["client_id"])
        op.create_index("ix_ops_service_requests_assigned_staff_id", "ops_service_requests", ["assigned_staff_id"])
        op.create_index("ix_ops_sr_status_staff", "ops_service_requests", ["status", "assigned_staff_id"])
        op.create_index("ix_ops_sr_client_created", "ops_service_requests", ["client_id", "created_at"])

    if "ops_client_notes" not in existing:
        op.create_table(
            "ops_client_notes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("note_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(length=64), nullable=False),
            sa.Column("staff_id", sa.String(length=64), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_ops_client_notes_note_id", "ops_client_notes", ["note_id"])
        op.create_index("ix_ops_client_notes_client_id", "ops_client_notes", ["client_id"])
        op.create_index("ix_ops_note_client_time", "ops_client_notes", ["client_id", "created_at"])

    if "ops_generated_reports" not in existing:
        op.create_table(
            "ops_generated_reports",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("report_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(length=64), nullable=False),
            sa.Column("kind", sa.String(length=32), nullable=False),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="PENDING"),
            sa.Column("storage_path", sa.String(length=500), nullable=True),
            sa.Column("hash_signature", sa.String(length=64), nullable=False),
            sa.Column("generated_by", sa.String(length=64), nullable=True),
            sa.Column("shared_with_client", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_ops_generated_reports_report_id", "ops_generated_reports", ["report_id"])
        op.create_index("ix_ops_generated_reports_client_id", "ops_generated_reports", ["client_id"])
        op.create_index("ix_ops_report_client_time", "ops_generated_reports", ["client_id", "created_at"])
        op.create_index("ix_ops_report_status", "ops_generated_reports", ["status"])

    if "ops_complaints" not in existing:
        op.create_table(
            "ops_complaints",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("complaint_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("receipt_channel", sa.String(length=16), nullable=False, server_default="DIRECT"),
            sa.Column("received_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("regulatory_due_at", sa.DateTime(), nullable=True),
            sa.Column("allegation_category", sa.String(length=64), nullable=False),
            sa.Column("severity", sa.String(length=16), nullable=False, server_default="MEDIUM"),
            sa.Column("compliance_owner_id", sa.String(length=64), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="OPEN"),
            sa.Column("scores_ref", sa.String(length=100), nullable=True),
            sa.Column("investigation_notes", sa.Text(), nullable=True),
            sa.Column("resolution_evidence", sa.Text(), nullable=True),
            sa.Column("legal_hold", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("monthly_disclosure_included", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
        )
        op.create_index("ix_ops_complaints_complaint_id", "ops_complaints", ["complaint_id"])
        op.create_index("ix_ops_complaints_client_id", "ops_complaints", ["client_id"])
        op.create_index("ix_ops_complaints_compliance_owner_id", "ops_complaints", ["compliance_owner_id"])
        op.create_index("ix_ops_complaint_status_due", "ops_complaints", ["status", "regulatory_due_at"])
        op.create_index("ix_ops_complaint_client_received", "ops_complaints", ["client_id", "received_at"])

    if "ops_approvals" not in existing:
        op.create_table(
            "ops_approvals",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("approval_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("subject_type", sa.String(length=40), nullable=False),
            sa.Column("subject_id", sa.String(length=64), nullable=False),
            sa.Column("subject_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("requested_action", sa.String(length=64), nullable=False),
            sa.Column("maker_staff_id", sa.String(length=64), nullable=False),
            sa.Column("checker_staff_id", sa.String(length=64), nullable=True),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="PENDING"),
            sa.Column("reason", sa.Text(), nullable=True),
            sa.Column("evidence", sa.JSON(), nullable=True),
            sa.Column("payload_hash", sa.String(length=64), nullable=False),
            sa.Column("idempotency_key", sa.String(length=128), nullable=True, unique=True),
            sa.Column("decided_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_ops_approvals_approval_id", "ops_approvals", ["approval_id"])
        op.create_index("ix_ops_approvals_subject_type", "ops_approvals", ["subject_type"])
        op.create_index("ix_ops_approvals_subject_id", "ops_approvals", ["subject_id"])
        op.create_index("ix_ops_approvals_maker_staff_id", "ops_approvals", ["maker_staff_id"])
        op.create_index("ix_ops_approvals_checker_staff_id", "ops_approvals", ["checker_staff_id"])
        op.create_index("ix_ops_approvals_idempotency_key", "ops_approvals", ["idempotency_key"])
        op.create_index("ix_ops_approval_status_created", "ops_approvals", ["status", "created_at"])
        op.create_index("ix_ops_approval_subject", "ops_approvals", ["subject_type", "subject_id"])

    if "ops_interactions" not in existing:
        op.create_table(
            "ops_interactions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("interaction_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("lead_id", sa.String(length=64), nullable=True),
            sa.Column("channel", sa.String(length=16), nullable=False),
            sa.Column("direction", sa.String(length=16), nullable=False, server_default="OUTBOUND"),
            sa.Column("summary", sa.Text(), nullable=False),
            sa.Column("staff_id", sa.String(length=64), nullable=False),
            sa.Column("delivery_status", sa.String(length=24), nullable=True, server_default="SENT"),
            sa.Column("evidence_url", sa.String(length=500), nullable=True),
            sa.Column("occurred_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("ix_ops_interactions_interaction_id", "ops_interactions", ["interaction_id"])
        op.create_index("ix_ops_interactions_client_id", "ops_interactions", ["client_id"])
        op.create_index("ix_ops_interactions_lead_id", "ops_interactions", ["lead_id"])
        op.create_index("ix_ops_interactions_staff_id", "ops_interactions", ["staff_id"])
        op.create_index("ix_ops_interaction_client_occurred", "ops_interactions", ["client_id", "occurred_at"])
        op.create_index("ix_ops_interaction_lead_occurred", "ops_interactions", ["lead_id", "occurred_at"])

    if "ops_incidents" not in existing:
        op.create_table(
            "ops_incidents",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("incident_id", sa.String(length=64), nullable=False, unique=True),
            sa.Column("severity", sa.String(length=16), nullable=False, server_default="SEV2"),
            sa.Column("title", sa.String(length=300), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="OPEN"),
            sa.Column("commander_staff_id", sa.String(length=64), nullable=True),
            sa.Column("affected_integrations", sa.JSON(), nullable=True),
            sa.Column("impact_summary", sa.Text(), nullable=True),
            sa.Column("detected_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("acknowledged_at", sa.DateTime(), nullable=True),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("postmortem_notes", sa.Text(), nullable=True),
        )
        op.create_index("ix_ops_incidents_incident_id", "ops_incidents", ["incident_id"])
        op.create_index("ix_ops_incidents_commander_staff_id", "ops_incidents", ["commander_staff_id"])
        op.create_index("ix_ops_incident_status_sev", "ops_incidents", ["status", "severity"])

    if "ops_audit_log" in existing:
        audit_cols = _existing_columns("ops_audit_log")
        if "prev_hash" not in audit_cols:
            op.add_column("ops_audit_log", sa.Column("prev_hash", sa.String(length=64), nullable=True))
        if "request_id" not in audit_cols:
            op.add_column("ops_audit_log", sa.Column("request_id", sa.String(length=64), nullable=True))
            op.create_index("ix_ops_audit_log_request_id", "ops_audit_log", ["request_id"])
        if "reason" not in audit_cols:
            op.add_column("ops_audit_log", sa.Column("reason", sa.Text(), nullable=True))


def downgrade() -> None:
    existing = _existing_tables()
    if "ops_audit_log" in existing:
        audit_cols = _existing_columns("ops_audit_log")
        with op.batch_alter_table("ops_audit_log") as batch_op:
            if "reason" in audit_cols:
                batch_op.drop_column("reason")
            if "request_id" in audit_cols:
                batch_op.drop_index("ix_ops_audit_log_request_id")
                batch_op.drop_column("request_id")
            if "prev_hash" in audit_cols:
                batch_op.drop_column("prev_hash")
    for table in reversed(_OPS_TABLES):
        if table in existing:
            op.drop_table(table)
