"""
Crucible Technologies Private Limited
Founder & Contributor Goal-Based Deliverables Equity Simulator (75 : 18 : 7)
==========================================================================
Promoter-Authorized Dynamic Milestone & Performance Equity Allocation Model.

Master Cap Table Architecture:
- Priyankit Raj (Promoter, MD & Statutory Principal Officer): 75.0% (Special Resolution Supermajority)
- Dedicated ESOP Trust Pool: 7.0% (Early-stage incorporation standard, expanding to 10% post-Series A)
- Founding Contributor Performance Pool (Deliverables-Earned): 18.0%
  * Dynamic, unallocated, meritocratic pool (NO artificial 5% caps!)
  * Contributors: Aryan (Distribution), Saurabh (Quant), Rohit (Engineering)
  * Allocation: Pro-rata relative share of verified deliverables earned.
  * Gate Trigger: Actual Commercial Launch (Feb/March 2027, Post-NISM RIA Certification)
  * Diwali (Nov 8, 2026): Purely internal sandbox demonstration (0.0% equity unlock)
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class MilestoneGoal:
    goal_id: str
    description: str
    category: str
    weight: float  # Percentage of contributor's internal score (sums to 100)
    target_metric: str
    achieved_value: float = 0.0
    target_value: float = 1.0
    is_binary: bool = False
    verified: bool = False
    notes: str = ""

    @property
    def completion_pct(self) -> float:
        if self.is_binary:
            return 100.0 if self.verified else 0.0
        if self.target_value <= 0:
            return 0.0
        ratio = min(1.0, max(0.0, self.achieved_value / self.target_value))
        return ratio * 100.0

    @property
    def weighted_score(self) -> float:
        return (self.completion_pct / 100.0) * self.weight


@dataclass
class ContributorProfile:
    name: str
    role: str
    goals: List[MilestoneGoal] = field(default_factory=list)

    @property
    def total_score(self) -> float:
        return sum(g.weighted_score for g in self.goals)


def build_default_contributor_matrix() -> Dict[str, ContributorProfile]:
    """
    Construct the ground-truth objective deliverables matrix for the 3 contributors.
    All milestones are anchored to the Post-Actual Launch (Feb/March 2027) trigger.
    """
    matrix: Dict[str, ContributorProfile] = {}

    # 1. ARYAN (Head of Wealth Solutions & Distribution)
    aryan_goals = [
        MilestoneGoal(
            goal_id="ARY-01",
            description="Empanelled CA Partnerships (HUF/Tax 70:30 signed agreements)",
            category="Distribution",
            weight=25.0,
            target_metric="Signed CA MOUs",
            target_value=10.0,
            achieved_value=3.0,
            notes="Aryan claimed meeting CAs; requires formal corporate signed MOUs.",
        ),
        MilestoneGoal(
            goal_id="ARY-02",
            description="Verified HNI Client Advisory Pipeline (Signed Mandates / LOIs)",
            category="Commercial AUM",
            weight=35.0,
            target_metric="Committed AUM (in ₹ Crores)",
            target_value=5.0,  # ₹5 Cr target
            achieved_value=0.5,
            notes="Requires verified CKYC-ready client commitments, not casual discussions.",
        ),
        MilestoneGoal(
            goal_id="ARY-03",
            description="Direct Cash Licensing Capital Deposit (BSE IAASB Fee Outlay)",
            category="Risk Capital",
            weight=20.0,
            target_metric="Corporate Wire Transfer (₹ Lakhs)",
            target_value=4.0,  # ₹4 Lakhs
            achieved_value=0.0,
            is_binary=False,
            notes="Wiring ₹3L-₹4L cash into IDFC First corporate account for regulatory filing.",
        ),
        MilestoneGoal(
            goal_id="ARY-04",
            description="SEBI / BSE IAASB Form A Legal & Compliance Documentation",
            category="Regulatory Hygiene",
            weight=10.0,
            target_metric="Completed Annexures & CA net worth certifications",
            target_value=1.0,
            achieved_value=0.2,
            is_binary=True,
            verified=False,
            notes="Submission of all statutory declarations and fit & proper background records.",
        ),
        MilestoneGoal(
            goal_id="ARY-05",
            description="Full-Time Transition Execution",
            category="Commitment",
            weight=10.0,
            target_metric="Formal resignation & 100% full-time commitment post-launch",
            target_value=1.0,
            achieved_value=0.0,
            is_binary=True,
            verified=False,
            notes="Aryan's declared 30 min/day is capped at 0%; unlocks only upon full-time onboarding.",
        ),
    ]
    matrix["Aryan"] = ContributorProfile(
        name="Aryan",
        role="Head of Wealth Solutions & Distribution",
        goals=aryan_goals,
    )

    # 2. SAURABH (Quantitative Research & Portfolio Operations)
    saurabh_goals = [
        MilestoneGoal(
            goal_id="SRB-01",
            description="Historical MF Reconciler Cleansing & Rule Engine Specification",
            category="Quant Infrastructure",
            weight=30.0,
            target_metric="Cleaned dataset & automated error-handling rule engine",
            target_value=1.0,
            achieved_value=0.4,
            is_binary=True,
            verified=False,
            notes="Formalize data scrubbing rules on Priyankit's historical database dump.",
        ),
        MilestoneGoal(
            goal_id="SRB-02",
            description="Mathematical Methodology Dossiers (Aksh, Samanvay, Tejas, Shield)",
            category="Model Governance",
            weight=30.0,
            target_metric="Peer-reviewed institutional whitepapers with Sharpe/Sortino formulas",
            target_value=4.0,
            achieved_value=2.0,
            notes="Full methodology papers required for SEBI compliance inspection.",
        ),
        MilestoneGoal(
            goal_id="SRB-03",
            description="Zero-Error Factor Rebalance Operations (Post-Launch Q1 2027)",
            category="Operations",
            weight=25.0,
            target_metric="Consecutive clean monthly rebalance runs executed",
            target_value=2.0,
            achieved_value=0.0,
            notes="Executing monthly factor rank pipelines alongside Priyankit with zero drift error.",
        ),
        MilestoneGoal(
            goal_id="SRB-04",
            description="Weekly Sprint Commitment & SLA",
            category="Commitment",
            weight=15.0,
            target_metric="Active weekly research output (15+ hrs/wk verified)",
            target_value=1.0,
            achieved_value=0.6,
            is_binary=False,
            notes="Consistent active output rather than intermittent advisory remarks.",
        ),
    ]
    matrix["Saurabh"] = ContributorProfile(
        name="Saurabh",
        role="Quantitative Research & Portfolio Operations",
        goals=saurabh_goals,
    )

    # 3. ROHIT (Founding Frontend & Platform Engineer)
    rohit_goals = [
        MilestoneGoal(
            goal_id="ROH-01",
            description="Advisor Terminal Mockup & Interactive Prototype Delivery",
            category="Product UX",
            weight=25.0,
            target_metric="Functional interactive advisor desk for team/CA review",
            target_value=1.0,
            achieved_value=0.95,
            is_binary=True,
            verified=True,
            notes="Complete suitability profiler, IPS preview, and proposal studio.",
        ),
        MilestoneGoal(
            goal_id="ROH-02",
            description="Public Web Landing Overhaul (Sticky Scroll & Free Calculators)",
            category="Public Growth",
            weight=30.0,
            target_metric="Live, zero-AI-cost calculators & byldwealth-grade scroll storytelling",
            target_value=1.0,
            achieved_value=0.85,
            is_binary=True,
            verified=True,
            notes="High-converting top-of-funnel calculators matching Warm Linen luxury aesthetic.",
        ),
        MilestoneGoal(
            goal_id="ROH-03",
            description="Production 1-Tap Broker Gateway Execution Integration",
            category="Engineering",
            weight=30.0,
            target_metric="Zerodha / Dhan / Angel One non-discretionary order flow SLA",
            target_value=1.0,
            achieved_value=0.5,
            is_binary=True,
            verified=False,
            notes="Smooth order generation and biometric authorization workflow.",
        ),
        MilestoneGoal(
            goal_id="ROH-04",
            description="Critical Frontend Bug SLA & Stability",
            category="SLA",
            weight=15.0,
            target_metric="<48hr resolution on critical UI/UX defects",
            target_value=1.0,
            achieved_value=1.0,
            is_binary=True,
            verified=True,
            notes="Consistently responsive engineering delivery.",
        ),
    ]
    matrix["Rohit"] = ContributorProfile(
        name="Rohit",
        role="Founding Frontend & Platform Engineer",
        goals=rohit_goals,
    )

    # 4. ISHAAN / ESHAAN (Lead Generation, Campus Outreach & Operations)
    ishaan_goals = [
        MilestoneGoal(
            goal_id="ISH-01",
            description="College Intern Desk Setup & Recruitment (Free / ₹5k Stipend)",
            category="Lead Gen Operations",
            weight=30.0,
            target_metric="Active student interns recruited (NMIMS, NISM, etc.)",
            target_value=5.0,
            achieved_value=1.0,
            notes="Building intern team to do cold calls, research, and contact discovery.",
        ),
        MilestoneGoal(
            goal_id="ISH-02",
            description="Cold Calling & Feedback Prospecting Pipeline",
            category="Outreach Pipeline",
            weight=35.0,
            target_metric="Verified investor discovery calls completed",
            target_value=100.0,
            achieved_value=15.0,
            notes="Testing market instincts, booking portfolio reviews for advisory desk.",
        ),
        MilestoneGoal(
            goal_id="ISH-03",
            description="Social Media & Brand Campaign Distribution",
            category="Brand Growth",
            weight=20.0,
            target_metric="Content distribution runs & calculator landing page reach",
            target_value=1.0,
            achieved_value=0.3,
            notes="Distributing free portfolio architect tools across trader/student groups.",
        ),
        MilestoneGoal(
            goal_id="ISH-04",
            description="Full-Time Operational Dedication",
            category="Commitment",
            weight=15.0,
            target_metric="Active full-time daily operations participation",
            target_value=1.0,
            achieved_value=0.8,
            notes="Currently 100% free with no conflicting job obligations.",
        ),
    ]
    matrix["Ishaan"] = ContributorProfile(
        name="Ishaan",
        role="Lead Gen, Campus Outreach & Ops",
        goals=ishaan_goals,
    )

    return matrix


def run_simulation(matrix: Dict[str, ContributorProfile], total_pool_pct: float = 18.0) -> Dict:
    """
    Executes the dynamic competitive simulation across all contributors.
    No 5% artificial ceiling: Contributor equity is earned dynamically from the 18.0% pool.
    """
    results = {}
    sum_individual_scores = sum(profile.total_score for profile in matrix.values())
    max_possible_points = len(matrix) * 100.0  # 300.0 points total

    print("=" * 88)
    print(" CRUCIBLE TECHNOLOGIES - DYNAMIC CONTRIBUTOR DELIVERABLES SIMULATOR (75 : 18 : 7)")
    print(" Promoter: 75.0% Priyankit (Voting Supermajority) | ESOP: 7.0% | Pool: 18.0% Dynamic")
    print(" Trigger: POST-ACTUAL LAUNCH (Feb/March 2027) | NO 5% Artificial Cap - Pure Meritocracy")
    print("=" * 88)
    print()

    total_earned_equity = 0.0

    for name, profile in matrix.items():
        print(f"[{profile.name.upper()}] - {profile.role}")
        print(f"Dynamic Pool Access: Up to {total_pool_pct:.1f}% based on verified contribution")
        print("-" * 88)
        print(f"{'Goal ID':<8} {'Category':<18} {'Weight':<8} {'Achieved/Target':<18} {'Score':<8} {'Status'}")
        print("-" * 88)

        for g in profile.goals:
            target_str = f"{g.achieved_value:g} / {g.target_value:g}"
            status = "VERIFIED" if g.verified or g.completion_pct >= 100 else f"{g.completion_pct:.1f}%"
            print(f"{g.goal_id:<8} {g.category:<18} {g.weight:>5.1f}%  {target_str:<18} {g.weighted_score:>5.1f}%  {status}")

        score = profile.total_score
        
        # Absolute Earn-Out: Score / 300 total points * 18% pool
        earned_equity = round((score / max_possible_points) * total_pool_pct, 4)
        
        # Relative Share within earned pool (if 18% was fully distributed pro-rata)
        relative_share_pct = round((score / sum_individual_scores * 100.0) if sum_individual_scores > 0 else 0.0, 2)
        pro_rata_full_pool = round((score / sum_individual_scores * total_pool_pct) if sum_individual_scores > 0 else 0.0, 4)

        total_earned_equity += earned_equity

        print("-" * 88)
        print(f"Deliverables Score:        {score:.2f} / 100.00")
        print(f"Relative Share of Work:    {relative_share_pct:.2f}% of total team output")
        print(f"Earned Equity (Current):   {earned_equity:.4f}% of Company Total")
        print(f"Pro-Rata Full Pool Value:  {pro_rata_full_pool:.4f}% (if team hits 100% company target)")
        print()

        results[name] = {
            "role": profile.role,
            "deliverables_score": round(score, 2),
            "relative_work_share_pct": relative_share_pct,
            "earned_equity_pct": earned_equity,
            "pro_rata_full_pool_pct": pro_rata_full_pool,
        }

    reverted_to_treasury = round(total_pool_pct - total_earned_equity, 4)

    print("=" * 88)
    print(" POST-SIMULATION CAP TABLE SUMMARY (75 : 18 : 7)")
    print("=" * 88)
    print(f" 1. Priyankit Raj (Promoter & Managing Director): 75.0000% [Supermajority Control]")
    print(f" 2. Dedicated ESOP Trust Pool:                     7.0000% [Seed Incorporation Standard]")
    print(f" 3. Dynamic Contributor Pool Earned:               {total_earned_equity:>7.4f}%")
    for name, r in results.items():
        print(f"    * {name:<12} ({r['role'][:28]:<28}): {r['earned_equity_pct']:>7.4f}% (Relative: {r['relative_work_share_pct']:>5.1f}%)")
    print(f" 4. Unearned Pool Balance (Retained in Treasury):  {reverted_to_treasury:>7.4f}%")
    print(f" TOTAL SHARE CAPITAL:                             100.0000%")
    print("=" * 88)
    print(" SOURAV'S PROPOSAL AUDIT vs. DELIVERABLES REALITY")
    print("=" * 88)
    print(f" {'Shareholder':<16} {'Sourav PDF Proposal':<24} {'Deliverables Reality':<24} {'Governance Risk / Note'}")
    print("-" * 88)
    aryan_earned = results.get('Aryan', {}).get('earned_equity_pct', 0)
    saurabh_earned = results.get('Saurabh', {}).get('earned_equity_pct', 0)
    rohit_earned = results.get('Rohit', {}).get('earned_equity_pct', 0)
    ishaan_earned = results.get('Ishaan', {}).get('earned_equity_pct', 0)
    
    print(f" {'Priyankit (MD)':<16} {'35.80%':<24} {'75.0000%':<24} {'FATAL: Drops <50% voting majority (35.8%)!'}")
    print(f" {'Aryan':<16} {'19.50%':<24} {f'{aryan_earned:.4f}%':<24} {'19.5% for 30 mins/day armchair role'}")
    print(f" {'Sourav':<16} {'17.70%':<24} {f'{saurabh_earned:.4f}%':<24} {'Upfront claim vs unclosed reconciler'}")
    print(f" {'Rohit':<16} {'11.30%':<24} {f'{rohit_earned:.4f}%':<24} {'Part-time claim vs engineering delivery'}")
    print(f" {'Ishaan':<16} {'5.60%':<24} {f'{ishaan_earned:.4f}%':<24} {'Leaves in mo 14; unvested to pool'}")
    print(f" {'ESOP Pool':<16} {'10.00%':<24} {'7.0000%':<24} {'Incorporation seed reserve'}")
    print("-" * 88)
    print(" CRITICAL GOVERNANCE RISKS IN SOURAV'S PDF PROPOSAL:")
    print(" 1. Loss of Ordinary Majority (>50%): At 35.8%, Aryan (19.5%) + Sourav (17.7%) = 37.2%.")
    print("    Together, just Aryan + Sourav outvote Priyankit! With Rohit (11.3%), coalition = 48.5%.")
    print("    With Ishaan (5.6%), other 4 hold 54.1% and can unilaterally remove Priyankit as MD.")
    print(" 2. Board Capture: Sourav proposes 3 Directors (Priyankit, Aaryan, Sourav).")
    print("    Aaryan & Sourav hold 2/3 (66.7%) of Board votes and control company decisions from Day 1!")
    print(" 3. Loss of Supermajority (>=75%): Priyankit cannot pass any Special Resolution alone.")
    print(" 4. 55% Core Gifted Upfront: 55 pts locked on resumes/claims, while they give 30 mins/day.")
    print(" 5. Balancing Points Arbitrage: 5 points freed from pool are gifted 100% to Aryan, Sourav, Rohit.")
    print("=" * 88)

    return {
        "promoter_pct": 75.0,
        "esop_pool_pct": 7.0,
        "total_deliverables_pool_pct": 18.0,
        "total_earned_pct": total_earned_equity,
        "reverted_to_treasury_pct": reverted_to_treasury,
        "contributors": results,
    }


def main():
    parser = argparse.ArgumentParser(description="Simulate founder and contributor deliverables equity allocation.")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format.")
    args = parser.parse_args()

    matrix = build_default_contributor_matrix()
    res = run_simulation(matrix)

    if args.json:
        print("\n--- JSON OUTPUT ---")
        print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
