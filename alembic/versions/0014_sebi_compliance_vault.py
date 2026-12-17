"""SEBI IA 2026 compliance vault, households, fee caps, and immutable audit ledger.

Revision ID: 0014_sebi_compliance_vault
Revises: 0013_client_rls_rails
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0014_sebi_compliance_vault"
down_revision = "0013_client_rls_rails"
branch_labels = None
depends_on = None


def upgrade() -> None:
    insp = sa.inspect(op.get_bind())

    if not insp.has_table("households"):
        op.create_table(
            "households",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("primary_client_id", sa.String(length=64), sa.ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False),
            sa.Column("household_name", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("primary_client_id", name="uq_household_primary_client"),
        )

    if not insp.has_table("household_members"):
        op.create_table(
            "household_members",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("household_id", sa.String(length=64), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
            sa.Column("client_id", sa.String(length=64), sa.ForeignKey("client_profiles.id", ondelete="SET NULL"), nullable=True),
            sa.Column("pan_hash", sa.String(length=128), nullable=False),
            sa.Column("relationship_type", sa.String(length=24), nullable=False),
            sa.Column("full_name", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("household_id", "pan_hash", name="uq_household_member_pan"),
        )

    if not insp.has_table("advisory_subscriptions"):
        op.create_table(
            "advisory_subscriptions",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("household_id", sa.String(length=64), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
            sa.Column("client_id", sa.String(length=64), sa.ForeignKey("client_profiles.id", ondelete="CASCADE"), nullable=False),
            sa.Column("plan_name", sa.String(length=64), nullable=False),
            sa.Column("fee_mode", sa.String(length=16), nullable=False),
            sa.Column("annual_fee_inr", sa.Float(), nullable=False, server_default="0"),
            sa.Column("aua_bps", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("aua_snapshot_inr", sa.Float(), nullable=False, server_default="0"),
            sa.Column("billing_period_start", sa.Date(), nullable=False),
            sa.Column("billing_period_end", sa.Date(), nullable=False),
            sa.Column("cefcom_mandate_ref", sa.String(length=128), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not insp.has_table("fee_invoices"):
        op.create_table(
            "fee_invoices",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("subscription_id", sa.String(length=64), sa.ForeignKey("advisory_subscriptions.id", ondelete="CASCADE"), nullable=False),
            sa.Column("household_id", sa.String(length=64), sa.ForeignKey("households.id", ondelete="CASCADE"), nullable=False),
            sa.Column("invoice_number", sa.String(length=64), unique=True, nullable=False),
            sa.Column("fy_label", sa.String(length=16), nullable=False),
            sa.Column("base_fee_inr", sa.Float(), nullable=False),
            sa.Column("gst_inr", sa.Float(), nullable=False),
            sa.Column("total_inr", sa.Float(), nullable=False),
            sa.Column("cefcom_txn_ref", sa.String(length=128), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="ISSUED"),
            sa.Column("issued_at", sa.DateTime(), nullable=False),
            sa.Column("paid_at", sa.DateTime(), nullable=True),
        )

    if not insp.has_table("advisory_audit_ledger"):
        op.create_table(
            "advisory_audit_ledger",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("sequence_no", sa.Integer(), nullable=False),
            sa.Column("client_id", sa.String(length=64), nullable=True),
            sa.Column("household_id", sa.String(length=64), nullable=True),
            sa.Column("event_type", sa.String(length=48), nullable=False),
            sa.Column("payload_sha256", sa.String(length=64), nullable=False),
            sa.Column("prev_entry_sha256", sa.String(length=64), nullable=False),
            sa.Column("s3_object_key", sa.String(length=255), nullable=True),
            sa.Column("s3_version_id", sa.String(length=128), nullable=True),
            sa.Column("metadata_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("sequence_no", name="uq_audit_ledger_sequence_no"),
        )

    if not insp.has_table("restricted_securities_log"):
        op.create_table(
            "restricted_securities_log",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("basket_version_id", sa.String(length=64), nullable=False),
            sa.Column("instrument_id", sa.String(length=64), nullable=False),
            sa.Column("symbol", sa.String(length=32), nullable=False),
            sa.Column("isin", sa.String(length=24), nullable=False),
            sa.Column("action_side", sa.String(length=16), nullable=False),
            sa.Column("effective_from", sa.Date(), nullable=False),
            sa.Column("restricted_until", sa.Date(), nullable=False),
            sa.Column("employee_disclosure_notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not insp.has_table("regulatory_config"):
        op.create_table(
            "regulatory_config",
            sa.Column("id", sa.String(length=32), primary_key=True),
            sa.Column("entity_name", sa.String(length=255), nullable=False),
            sa.Column("sebi_reg_number", sa.String(length=64), nullable=False),
            sa.Column("basl_membership_id", sa.String(length=64), nullable=False),
            sa.Column("principal_officer_name", sa.String(length=128), nullable=False),
            sa.Column("principal_officer_email", sa.String(length=128), nullable=False),
            sa.Column("grievance_officer_name", sa.String(length=128), nullable=False),
            sa.Column("grievance_officer_email", sa.String(length=128), nullable=False),
            sa.Column("scores_url", sa.String(length=255), nullable=False),
            sa.Column("smart_odr_url", sa.String(length=255), nullable=False),
            sa.Column("investor_charter_md", sa.Text(), nullable=False),
            sa.Column("last_audit_status", sa.String(length=128), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not insp.has_table("complaint_records"):
        op.create_table(
            "complaint_records",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("source", sa.String(length=24), nullable=False),
            sa.Column("month_label", sa.String(length=16), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False),
            sa.Column("summary", sa.Text(), nullable=False),
            sa.Column("received_at", sa.DateTime(), nullable=False),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
        )

    if not insp.has_table("client_onboarding_gates"):
        op.create_table(
            "client_onboarding_gates",
            sa.Column("client_id", sa.String(length=64), sa.ForeignKey("client_profiles.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("kra_status", sa.String(length=24), nullable=False, server_default="PENDING"),
            sa.Column("kra_agency", sa.String(length=32), nullable=True),
            sa.Column("kra_ref", sa.String(length=128), nullable=True),
            sa.Column("kra_verified_at", sa.DateTime(), nullable=True),
            sa.Column("esign_status", sa.String(length=24), nullable=False, server_default="PENDING"),
            sa.Column("esign_provider", sa.String(length=32), nullable=True),
            sa.Column("esign_doc_id", sa.String(length=128), nullable=True),
            sa.Column("esign_sha256", sa.String(length=64), nullable=True),
            sa.Column("esign_signed_at", sa.DateTime(), nullable=True),
            sa.Column("ips_pdf_sha256", sa.String(length=64), nullable=True),
            sa.Column("ips_emailed_at", sa.DateTime(), nullable=True),
            sa.Column("onboarding_status", sa.String(length=32), nullable=False, server_default="PENDING_KYC"),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if op.get_bind().dialect.name == "postgresql":
        for tbl in (
            "households",
            "household_members",
            "advisory_subscriptions",
            "fee_invoices",
            "client_onboarding_gates",
        ):
            op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")

        # Explicit RLS policies matching 0013's app.current_user_sub pattern
        # (empty/unset setting permits system/ops jobs; set setting scopes to the owning Cognito sub).
        op.execute("""
            DROP POLICY IF EXISTS p_households_owner ON households;
            CREATE POLICY p_households_owner ON households
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR primary_client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR primary_client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                );

            DROP POLICY IF EXISTS p_household_members_owner ON household_members;
            CREATE POLICY p_household_members_owner ON household_members
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR household_id IN (
                        SELECT h.id FROM households h
                        JOIN client_profiles cp ON cp.id = h.primary_client_id
                        WHERE cp.external_user_id = current_setting('app.current_user_sub', true)
                    )
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR household_id IN (
                        SELECT h.id FROM households h
                        JOIN client_profiles cp ON cp.id = h.primary_client_id
                        WHERE cp.external_user_id = current_setting('app.current_user_sub', true)
                    )
                );

            DROP POLICY IF EXISTS p_advisory_subscriptions_owner ON advisory_subscriptions;
            CREATE POLICY p_advisory_subscriptions_owner ON advisory_subscriptions
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                );

            DROP POLICY IF EXISTS p_fee_invoices_owner ON fee_invoices;
            CREATE POLICY p_fee_invoices_owner ON fee_invoices
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR household_id IN (
                        SELECT h.id FROM households h
                        JOIN client_profiles cp ON cp.id = h.primary_client_id
                        WHERE cp.external_user_id = current_setting('app.current_user_sub', true)
                    )
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR household_id IN (
                        SELECT h.id FROM households h
                        JOIN client_profiles cp ON cp.id = h.primary_client_id
                        WHERE cp.external_user_id = current_setting('app.current_user_sub', true)
                    )
                );

            DROP POLICY IF EXISTS p_client_onboarding_gates_owner ON client_onboarding_gates;
            CREATE POLICY p_client_onboarding_gates_owner ON client_onboarding_gates
                USING (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                )
                WITH CHECK (
                    current_setting('app.current_user_sub', true) IS NULL
                    OR current_setting('app.current_user_sub', true) = ''
                    OR client_id IN (
                        SELECT id FROM client_profiles
                        WHERE external_user_id = current_setting('app.current_user_sub', true)
                    )
                );
        """)

        op.execute("""
            CREATE OR REPLACE FUNCTION fn_advisory_audit_ledger_immutable()
            RETURNS TRIGGER AS $$
            BEGIN
                RAISE EXCEPTION 'advisory_audit_ledger is append-only (WORM); UPDATE/DELETE prohibited';
            END;
            $$ LANGUAGE plpgsql;

            DROP TRIGGER IF EXISTS trg_advisory_audit_ledger_immutable ON advisory_audit_ledger;
            CREATE TRIGGER trg_advisory_audit_ledger_immutable
                BEFORE UPDATE OR DELETE ON advisory_audit_ledger
                FOR EACH ROW
                EXECUTE FUNCTION fn_advisory_audit_ledger_immutable();
        """)


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS trg_advisory_audit_ledger_immutable ON advisory_audit_ledger;")
        op.execute("DROP FUNCTION IF EXISTS fn_advisory_audit_ledger_immutable();")
    for tbl in (
        "client_onboarding_gates",
        "complaint_records",
        "regulatory_config",
        "restricted_securities_log",
        "advisory_audit_ledger",
        "fee_invoices",
        "advisory_subscriptions",
        "household_members",
        "households",
    ):
        op.drop_table(tbl)
