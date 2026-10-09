"""
Tests for CRM Pipeline and User Activity Telemetry APIs
========================================================
Validates:
1. Public /api/v1/telemetry/event ingestion
2. Public /api/v1/waitlist/join flow with dynamic lead scoring
3. Internal /ops/api/v1/crm/leads listing, filters, and patching
4. Internal /ops/api/v1/crm/leads/{id}/call-log recording
5. Internal /ops/api/v1/crm/stats metrics calculation
6. Internal /ops/api/v1/telemetry/live streaming
7. Internal /ops/api/v1/telemetry/funnel 6-step conversion calculation
8. Internal /ops/api/v1/telemetry/radar high-intent alerts
"""

import pytest
from fastapi.testclient import TestClient

from src.api.app import app

client = TestClient(app)


def test_public_telemetry_event_recording():
    res = client.post(
        "/api/v1/telemetry/event",
        json={
            "session_id": "TEST-SES-001",
            "event_type": "PAGE_VIEW",
            "page_path": "/security",
            "metadata": {"section": "Direct Demat"},
            "geo_city": "Mumbai",
        },
    )
    assert res.status_code == 200
    assert res.json()["status"] == "recorded"


def test_public_waitlist_signup_flow():
    res = client.post(
        "/api/v1/waitlist/join",
        json={
            "full_name": "Kavita Rao",
            "email": "kavita.rao@testinvestor.in",
            "phone": "+91 98200 99881",
            "city": "Bengaluru",
            "portfolio_size_inr": 3_500_000.0,
            "current_broker": "Zerodha",
            "esop_company": "INFY",
            "session_id": "TEST-SES-001",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] in ("created", "updated")
    assert "lead_id" in data


def test_crm_leads_listing_and_filter():
    res = client.get("/ops/api/v1/crm/leads")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 5
    assert len(data["leads"]) >= 5

    # Filter by stage
    res_filt = client.get("/ops/api/v1/crm/leads?stage=WAITLIST")
    assert res_filt.status_code == 200


def test_crm_lead_stage_patch_and_call_log():
    # Fetch first lead
    leads = client.get("/ops/api/v1/crm/leads").json()["leads"]
    target_id = leads[0]["lead_id"]

    # Patch stage
    res_patch = client.patch(
        f"/ops/api/v1/crm/leads/{target_id}",
        json={"pipeline_stage": "DISCOVERY_SCHEDULED", "notes": "Updated note from pytest."},
    )
    assert res_patch.status_code == 200
    assert res_patch.json()["stage"] == "DISCOVERY_SCHEDULED"

    # Add call log
    res_call = client.post(
        f"/ops/api/v1/crm/leads/{target_id}/call-log",
        json={
            "notes": "Discussed direct demat indexing advantages over mutual fund expense ratios.",
            "caller": "Aryan",
            "next_action": "Send proposal on Monday",
            "stage_update": "DISCOVERY_SCHEDULED",
        },
    )
    assert res_call.status_code == 200
    assert res_call.json()["status"] == "logged"


def test_crm_stats_pipeline_calculation():
    res = client.get("/ops/api/v1/crm/stats")
    assert res.status_code == 200
    stats = res.json()
    assert stats["total_leads"] >= 5
    assert stats["pipeline_aum_cr"] > 0
    assert stats["high_intent_hniz_count"] >= 1
    assert stats["charter_slots_target"] == 50


def test_telemetry_live_and_funnel():
    res_live = client.get("/ops/api/v1/telemetry/live?limit=10")
    assert res_live.status_code == 200
    assert res_live.json()["count"] >= 1

    res_funnel = client.get("/ops/api/v1/telemetry/funnel")
    assert res_funnel.status_code == 200
    funnel = res_funnel.json()
    assert len(funnel["funnel_steps"]) == 6
    assert funnel["top_of_funnel"] > 0

    res_radar = client.get("/ops/api/v1/telemetry/radar")
    assert res_radar.status_code == 200
