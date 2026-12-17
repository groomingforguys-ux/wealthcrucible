"""Abstract ExecutionAdapter interface with strict approval gate and DRY_RUN=true default."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from src.three_baskets.models import ExecutionOrderModel, ProposedLeg, RebalanceProposalModel


class ApprovalGateError(PermissionError):
    """Raised when placeBatch() is called on an unapproved proposal or missing approval_meta."""


@dataclass(frozen=True)
class OrderPreview:
    proposal_id: str
    execution_rail: str
    dry_run: bool
    total_estimated_inr: float
    leg_count: int
    payloads: list[dict[str, Any]]


@dataclass(frozen=True)
class OrderStatusResult:
    external_order_id: str
    status: str
    filled_qty_or_amount: float
    message: str


@dataclass(frozen=True)
class SyncedHolding:
    instrument_id: str
    symbol: str
    isin: str
    quantity_or_units: float
    avg_cost: float
    folio_number: str | None = None


def get_execution_mode() -> str:
    mode = (os.getenv("SIKKA_EXECUTION_MODE") or "").strip().upper()
    if mode in ("DRY_RUN", "UAT", "LIVE"):
        return mode
    raw = os.getenv("DRY_RUN", "true").strip().lower()
    return "LIVE" if raw in ("false", "0", "no") else "DRY_RUN"


def is_dry_run_default() -> bool:
    return get_execution_mode() == "DRY_RUN"


class ExecutionAdapter(ABC):
    """Unified interface for Demat Exchange and RTA Mutual Fund execution rails."""

    def __init__(self, *, dry_run: bool | None = None, execution_mode: str | None = None) -> None:
        self.execution_mode = (execution_mode or get_execution_mode()).upper()
        self.dry_run = (self.execution_mode == "DRY_RUN") if dry_run is None else dry_run

    @staticmethod
    def assert_proposal_approved(proposal: RebalanceProposalModel) -> None:
        if proposal.status != "APPROVED":
            raise ApprovalGateError(
                f"Cannot execute proposal {proposal.id}: status is '{proposal.status}', must be 'APPROVED'."
            )
        if not proposal.approval_meta:
            raise ApprovalGateError(
                f"Cannot execute proposal {proposal.id}: approval_meta is missing."
            )

    @abstractmethod
    def preview_order(self, leg: ProposedLeg, client_context: dict[str, Any]) -> dict[str, Any]:
        """Build rail-specific order preview payload without submitting."""

    @abstractmethod
    def place_batch(
        self,
        proposal: RebalanceProposalModel,
        client_context: dict[str, Any],
    ) -> list[ExecutionOrderModel]:
        """Submit approved proposal legs in sequence_order (sells before buys)."""

    @abstractmethod
    def get_order_status(self, external_order_id: str, client_context: dict[str, Any]) -> OrderStatusResult:
        """Query order status from the execution rail."""

    @abstractmethod
    def sync_holdings(self, client_context: dict[str, Any]) -> list[SyncedHolding]:
        """Reconcile client holdings from broker Demat or RTA folios."""
