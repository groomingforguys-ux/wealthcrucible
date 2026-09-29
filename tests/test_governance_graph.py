"""
Unit tests for Corporate Governance Knowledge Graph.
===================================================
Tests board limits, circular fund flows, auditor sanctions, and pledge severity.
"""

import pytest
from src.graph.governance_graph import (
    AuditorRiskCategory,
    GovernanceKnowledgeGraph,
    GovernanceRiskLevel,
)


def test_clean_company_governance():
    graph = GovernanceKnowledgeGraph()
    graph.add_company(
        ticker="TCS",
        name="Tata Consultancy Services Ltd",
        sector="Information Technology",
        promoter_holding_pct=72.0,
        promoter_pledge_pct=0.0,
        annual_revenue_cr=240000.0,
        market_cap_cr=1400000.0,
    )
    graph.add_director(din="0001", name="K. Krithivasan", is_independent=False)
    graph.link_directorship(din="0001", ticker="TCS")

    graph.add_auditor(firm_name="BSR & Co LLP", nfra_flagged=False)
    graph.link_auditor("BSR & Co LLP", "TCS", "FY2026")

    report = graph.analyze_company_governance("TCS")
    assert report.governance_score >= 80
    assert report.risk_level == GovernanceRiskLevel.LOW
    assert report.circular_rpt_detected is False
    assert report.auditor_risk == AuditorRiskCategory.CLEAN
    assert len(report.flagged_issues) == 0


def test_fraud_and_circular_rpt_detection():
    graph = GovernanceKnowledgeGraph()
    graph.add_company(
        ticker="SHADYSCRIP",
        name="Shady Infrastructure Ltd",
        sector="Real Estate",
        promoter_holding_pct=55.0,
        promoter_pledge_pct=78.5,  # Extreme pledge
        annual_revenue_cr=1000.0,
        market_cap_cr=800.0,
    )

    # Add bad auditor
    graph.add_auditor(firm_name="FlyByNight Auditors", nfra_flagged=True, mid_term_resignations=2)
    graph.link_auditor(
        "FlyByNight Auditors",
        "SHADYSCRIP",
        financial_year="FY2026",
        opinion_type="QUALIFIED",
        resigned_midterm=True,
    )

    # Add circular RPT: SHADYSCRIP -> Shell Entity -> SHADYSCRIP
    graph.link_related_party_transaction(
        from_ticker="SHADYSCRIP",
        to_entity_name="ALPHA_SHELL_PVT_LTD",
        amount_cr=450.0,  # 45% of revenue
        transaction_type="LOAN_ADVANCE",
    )
    graph.link_inter_entity_guarantee(
        from_entity_name="ALPHA_SHELL_PVT_LTD",
        to_ticker="SHADYSCRIP",
        amount_cr=450.0,
    )

    report = graph.analyze_company_governance("SHADYSCRIP")
    assert report.governance_score < 40
    assert report.risk_level == GovernanceRiskLevel.CRITICAL
    assert report.circular_rpt_detected is True
    assert report.auditor_risk == AuditorRiskCategory.NFRA_SANCTIONED
    assert any("Circular fund flow" in issue for issue in report.flagged_issues)
    assert any("Extreme promoter pledge" in issue for issue in report.flagged_issues)
