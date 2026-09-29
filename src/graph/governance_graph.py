"""
Corporate Governance & Forensic Knowledge Graph
=================================================
NetworkX-based entity resolution and governance risk modeling for Indian
capital markets (NSE/BSE / MCA filings).

Models multi-dimensional relationships:
  - Company <-> Director (MCA DIN resolution, board overboarding, audit committees)
  - Company <-> Auditor (Statutory audit history, mid-term resignations, NFRA actions)
  - Company <-> Related Party (Circular loans, corporate guarantees, siphon risk)
  - Conglomerate Cross-Holdings (Pledged share cascading sell-off contagion)

Strict Zero-Math Invariant:
  All graph metrics (centrality, clustering, cycle detection, pledge risk)
  are computed deterministically via NetworkX / SciPy and output as immutable
  Pydantic schemas for the Forensic Auditor agent.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

import networkx as nx
from pydantic import BaseModel, Field

from src.exceptions import EntityResolutionError, InvalidUniverseError

logger = logging.getLogger(__name__)


# =============================================================================
# Domain Enums and Schemas
# =============================================================================

class GovernanceRiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AuditorRiskCategory(str, Enum):
    CLEAN = "CLEAN"
    MID_TERM_RESIGNATION = "MID_TERM_RESIGNATION"
    NFRA_SANCTIONED = "NFRA_SANCTIONED"
    DISQUALIFIED = "DISQUALIFIED"


class GovernanceRiskReport(BaseModel):
    """
    Deterministic governance and forensic audit report for a scrip.
    Feeds directly into the Forensic Auditor agent as immutable evidence.
    """
    ticker: str
    governance_score: int = Field(
        ge=0, le=100,
        description="0-100 score where 100 is pristine governance and 0 is severe distress/fraud."
    )
    risk_level: GovernanceRiskLevel
    promoter_pledge_pct: float = Field(
        ge=0.0, le=100.0,
        description="Percentage of promoter holding pledged as collateral."
    )
    busy_directors_count: int = Field(
        default=0,
        description="Number of directors exceeding SEBI LODR board membership limits."
    )
    auditor_risk: AuditorRiskCategory = Field(
        default=AuditorRiskCategory.CLEAN,
        description="Risk category of the current statutory auditor."
    )
    circular_rpt_detected: bool = Field(
        default=False,
        description="True if circular related-party transaction loops were detected in the graph."
    )
    total_rpt_exposure_cr: float = Field(
        default=0.0,
        description="Total related-party transaction value in Crores INR."
    )
    rpt_to_revenue_pct: float = Field(
        default=0.0,
        description="Total RPT as percentage of annual revenue."
    )
    cross_holding_group_risk: float = Field(
        default=0.0,
        description="Systemic contagion score from group cross-guarantees (0-1)."
    )
    flagged_issues: list[str] = Field(
        default_factory=list,
        description="List of specific statutory or forensic red flags identified."
    )


# =============================================================================
# Graph Implementation
# =============================================================================

class GovernanceKnowledgeGraph:
    """
    Multi-relational graph database constructed using NetworkX.
    Maintains companies, directors, statutory auditors, and related parties.
    """

    def __init__(self) -> None:
        self.graph = nx.MultiDiGraph()
        self._ticker_to_node: dict[str, str] = {}

    def add_company(
        self,
        ticker: str,
        name: str,
        sector: str,
        promoter_holding_pct: float,
        promoter_pledge_pct: float,
        annual_revenue_cr: float,
        market_cap_cr: float,
    ) -> str:
        """Add a listed company node."""
        node_id = f"COMPANY:{ticker}"
        self.graph.add_node(
            node_id,
            type="COMPANY",
            ticker=ticker,
            name=name,
            sector=sector,
            promoter_holding_pct=float(promoter_holding_pct),
            promoter_pledge_pct=float(promoter_pledge_pct),
            annual_revenue_cr=float(annual_revenue_cr),
            market_cap_cr=float(market_cap_cr),
        )
        self._ticker_to_node[ticker] = node_id
        return node_id

    def add_director(
        self,
        din: str,
        name: str,
        is_independent: bool = True,
        is_promoter: bool = False,
    ) -> str:
        """Add an individual director node identified by MCA DIN."""
        node_id = f"DIRECTOR:{din}"
        self.graph.add_node(
            node_id,
            type="DIRECTOR",
            din=din,
            name=name,
            is_independent=is_independent,
            is_promoter=is_promoter,
        )
        return node_id

    def add_auditor(
        self,
        firm_name: str,
        nfra_flagged: bool = False,
        mid_term_resignations: int = 0,
    ) -> str:
        """Add a statutory auditing firm node."""
        node_id = f"AUDITOR:{firm_name.upper().strip()}"
        self.graph.add_node(
            node_id,
            type="AUDITOR",
            name=firm_name,
            nfra_flagged=nfra_flagged,
            mid_term_resignations=mid_term_resignations,
        )
        return node_id

    def add_related_entity(
        self,
        entity_name: str,
        entity_type: Literal["SUBSIDIARY", "PROMOTER_GROUP", "SHELL_SUSPECT", "JV"],
    ) -> str:
        """Add an unlisted or group entity node."""
        node_id = f"ENTITY:{entity_name.upper().strip()}"
        self.graph.add_node(
            node_id,
            type="ENTITY",
            name=entity_name,
            entity_type=entity_type,
        )
        return node_id

    def link_directorship(
        self,
        din: str,
        ticker: str,
        designation: str = "Independent Director",
        is_audit_committee_chair: bool = False,
        is_audit_committee_member: bool = False,
    ) -> None:
        """Link a director to a listed company board."""
        dir_id = f"DIRECTOR:{din}"
        comp_id = f"COMPANY:{ticker}"

        if dir_id not in self.graph:
            raise EntityResolutionError(
                f"Director DIN {din} not registered in graph before linking.",
                entity=din,
                details={"ticker": ticker},
            )
        if comp_id not in self.graph:
            raise EntityResolutionError(
                f"Company {ticker} not registered in graph before linking.",
                entity=ticker,
                details={"din": din},
            )

        self.graph.add_edge(
            dir_id,
            comp_id,
            relation="DIRECTOR_OF",
            designation=designation,
            is_audit_committee_chair=is_audit_committee_chair,
            is_audit_committee_member=is_audit_committee_member,
        )

    def link_auditor(
        self,
        firm_name: str,
        ticker: str,
        financial_year: str,
        opinion_type: Literal["UNMODIFIED", "QUALIFIED", "ADVERSE", "DISCLAIMER"] = "UNMODIFIED",
        resigned_midterm: bool = False,
    ) -> None:
        """Link an auditor to a listed company."""
        aud_id = f"AUDITOR:{firm_name.upper().strip()}"
        comp_id = f"COMPANY:{ticker}"

        if aud_id not in self.graph:
            self.add_auditor(firm_name)
        if comp_id not in self.graph:
            raise EntityResolutionError(
                f"Company {ticker} not registered in graph before linking auditor.",
                entity=ticker,
            )

        self.graph.add_edge(
            aud_id,
            comp_id,
            relation="AUDITS",
            financial_year=financial_year,
            opinion_type=opinion_type,
            resigned_midterm=resigned_midterm,
        )

    def link_related_party_transaction(
        self,
        from_ticker: str,
        to_entity_name: str,
        amount_cr: float,
        transaction_type: Literal["LOAN_ADVANCE", "SALES", "PURCHASE", "CORPORATE_GUARANTEE"],
    ) -> None:
        """Link a company to another entity via financial transaction."""
        from_id = f"COMPANY:{from_ticker}"
        to_id = f"ENTITY:{to_entity_name.upper().strip()}"

        if from_id not in self.graph:
            raise EntityResolutionError(f"Origin company {from_ticker} not in graph.", entity=from_ticker)
        if to_id not in self.graph:
            self.add_related_entity(to_entity_name, "PROMOTER_GROUP")

        self.graph.add_edge(
            from_id,
            to_id,
            relation="RPT_TRANSACTION",
            amount_cr=float(amount_cr),
            transaction_type=transaction_type,
        )

    def link_inter_entity_guarantee(
        self,
        from_entity_name: str,
        to_ticker: str,
        amount_cr: float,
    ) -> None:
        """Link an entity back to a company (detecting circular guarantees)."""
        from_id = f"ENTITY:{from_entity_name.upper().strip()}"
        to_id = f"COMPANY:{to_ticker}"

        if from_id not in self.graph:
            self.add_related_entity(from_entity_name, "PROMOTER_GROUP")
        if to_id not in self.graph:
            raise EntityResolutionError(f"Destination company {to_ticker} not in graph.", entity=to_ticker)

        self.graph.add_edge(
            from_id,
            to_id,
            relation="GUARANTEE_BACK",
            amount_cr=float(amount_cr),
        )

    # =========================================================================
    # Deterministic Governance Analysis
    # =========================================================================

    def analyze_company_governance(self, ticker: str) -> GovernanceRiskReport:
        """
        Evaluate full deterministic corporate governance health for a scrip.
        Computes statutory violations, circularities, auditor credibility, and pledge risks.
        """
        comp_id = self._ticker_to_node.get(ticker)
        if not comp_id or comp_id not in self.graph:
            raise EntityResolutionError(
                f"Cannot evaluate governance: Company {ticker} not found in knowledge graph.",
                entity=ticker,
            )

        company_data = self.graph.nodes[comp_id]
        score = 100
        flags: list[str] = []

        # ── 1. Promoter Pledge Analysis ───────────────────────────
        pledge_pct = float(company_data.get("promoter_pledge_pct", 0.0))
        if pledge_pct > 50.0:
            score -= 40
            flags.append(f"CRITICAL: Extreme promoter pledge ({pledge_pct:.1f}%). High margin call risk.")
        elif pledge_pct > 20.0:
            score -= 20
            flags.append(f"HIGH: Elevated promoter pledge ({pledge_pct:.1f}%).")
        elif pledge_pct > 5.0:
            score -= 5
            flags.append(f"MODERATE: Moderate promoter pledge ({pledge_pct:.1f}%).")

        # ── 2. Board Overboarding & Busy Director Analysis ────────
        # Under SEBI LODR Reg 17A, an individual cannot be a director in >7 listed entities
        busy_directors = 0
        directors_in_edges = [
            (u, v, d) for u, v, d in self.graph.in_edges(comp_id, data=True)
            if d.get("relation") == "DIRECTOR_OF"
        ]

        for dir_node, _, edge_data in directors_in_edges:
            # Count total listed boards this director sits on across the graph
            all_boards = [
                v for _, v, ed in self.graph.out_edges(dir_node, data=True)
                if ed.get("relation") == "DIRECTOR_OF"
            ]
            if len(all_boards) > 7:
                busy_directors += 1
                dir_name = self.graph.nodes[dir_node].get("name", dir_node)
                flags.append(
                    f"SEBI LODR Violation: Director {dir_name} sits on {len(all_boards)} listed boards (limit: 7)."
                )

        if busy_directors > 0:
            score -= min(busy_directors * 10, 25)

        # ── 3. Statutory Auditor Risk ─────────────────────────────
        auditor_risk = AuditorRiskCategory.CLEAN
        auditor_edges = [
            (u, v, d) for u, v, d in self.graph.in_edges(comp_id, data=True)
            if d.get("relation") == "AUDITS"
        ]

        for aud_node, _, aud_data in auditor_edges:
            auditor_node_data = self.graph.nodes[aud_node]
            if auditor_node_data.get("nfra_flagged", False):
                auditor_risk = AuditorRiskCategory.NFRA_SANCTIONED
                score -= 30
                flags.append(f"REGULATORY ACTION: Auditor {auditor_node_data.get('name')} sanctioned by NFRA.")

            if aud_data.get("resigned_midterm", False):
                if auditor_risk != AuditorRiskCategory.NFRA_SANCTIONED:
                    auditor_risk = AuditorRiskCategory.MID_TERM_RESIGNATION
                score -= 35
                flags.append("RED FLAG: Statutory auditor resigned mid-tenure without completing financial year.")

            opinion = aud_data.get("opinion_type", "UNMODIFIED")
            if opinion in ("QUALIFIED", "ADVERSE", "DISCLAIMER"):
                score -= 25
                flags.append(f"AUDIT OPINION: Auditor issued {opinion} opinion on financial statements.")

        # ── 4. Related-Party Transactions & Circularity ───────────
        rpt_edges = [
            (u, v, d) for u, v, d in self.graph.out_edges(comp_id, data=True)
            if d.get("relation") == "RPT_TRANSACTION"
        ]

        total_rpt_cr = sum(float(d.get("amount_cr", 0.0)) for _, _, d in rpt_edges)
        annual_rev = float(company_data.get("annual_revenue_cr", 1.0))
        rpt_ratio_pct = (total_rpt_cr / annual_rev * 100.0) if annual_rev > 0 else 0.0

        if rpt_ratio_pct > 25.0:
            score -= 25
            flags.append(f"HIGH RPT: Related-party transactions equal {rpt_ratio_pct:.1f}% of annual revenue.")
        elif rpt_ratio_pct > 10.0:
            score -= 10
            flags.append(f"MODERATE RPT: Related-party transactions equal {rpt_ratio_pct:.1f}% of annual revenue.")

        # Check circular graph paths (Company -> Related Entity -> Company)
        circular_rpt = False
        for _, related_node, _ in rpt_edges:
            # Check if there is any reverse path from related_node back to comp_id
            if nx.has_path(self.graph, related_node, comp_id):
                circular_rpt = True
                score -= 35
                flags.append(
                    f"FORENSIC FRAUD ALERT: Circular fund flow detected between {ticker} and {related_node}."
                )
                break

        # ── 5. Graph Conglomerate Contagion ───────────────────────
        # Degree centrality of company in RPT and director network
        undirected_view = self.graph.to_undirected(as_view=True)
        degree = undirected_view.degree(comp_id) if comp_id in undirected_view else 0
        contagion_score = min(float(degree) / 20.0, 1.0)

        # ── Determine Final Risk Level ────────────────────────────
        final_score = max(0, min(100, score))
        if final_score >= 80 and not circular_rpt and auditor_risk == AuditorRiskCategory.CLEAN:
            risk_level = GovernanceRiskLevel.LOW
        elif final_score >= 60:
            risk_level = GovernanceRiskLevel.MEDIUM
        elif final_score >= 40:
            risk_level = GovernanceRiskLevel.HIGH
        else:
            risk_level = GovernanceRiskLevel.CRITICAL

        return GovernanceRiskReport(
            ticker=ticker,
            governance_score=final_score,
            risk_level=risk_level,
            promoter_pledge_pct=pledge_pct,
            busy_directors_count=busy_directors,
            auditor_risk=auditor_risk,
            circular_rpt_detected=circular_rpt,
            total_rpt_exposure_cr=round(total_rpt_cr, 2),
            rpt_to_revenue_pct=round(rpt_ratio_pct, 2),
            cross_holding_group_risk=round(contagion_score, 4),
            flagged_issues=flags,
        )
