"""Personalization & Client Overlay subpackage."""

from src.personalization.advisory_rules import StatutoryRules, rules_current
from src.personalization.financial_planner import FinancialPlan, HouseholdFactbase, compose_plan
from src.personalization.models import (
    CapitalBand,
    ClientConstraint,
    ClientProfile,
    ConstraintType,
    ProposedTrade,
    RebalanceProposal,
    RiskProfile,
    TaxLot,
)
from src.personalization.simulator import (
    CohortSimulationResult,
    PopulationSimulationReport,
    SyntheticClientSimulator,
)
from src.personalization.smart_sip import allocate_smart_sip
from src.personalization.solver import PersonalizationSolver
from src.personalization.tax_harvester import HarvestOpportunity, TaxHarvester

__all__ = [
    "CapitalBand",
    "ClientConstraint",
    "ClientProfile",
    "CohortSimulationResult",
    "ConstraintType",
    "HarvestOpportunity",
    "PersonalizationSolver",
    "PopulationSimulationReport",
    "ProposedTrade",
    "RebalanceProposal",
    "RiskProfile",
    "SyntheticClientSimulator",
    "TaxHarvester",
    "TaxLot",
    "allocate_smart_sip",
    "StatutoryRules",
    "rules_current",
    "FinancialPlan",
    "HouseholdFactbase",
    "compose_plan",
]
