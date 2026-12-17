"""MfRailAdapter for BSE StAR MF v2.0 / MfAPIs / AssetPlus mutual fund execution rails."""

from __future__ import annotations

import os
import uuid
from typing import Any

from src.three_baskets.execution.base import (
    ApprovalGateError,
    ExecutionAdapter,
    OrderStatusResult,
    SyncedHolding,
)
from src.three_baskets.execution.providers.bse_star_mf import BseStarMfV2Client
from src.three_baskets.execution.providers.mfapis_provider import MfApisClient
from src.three_baskets.models import ExecutionOrderModel, ProposedLeg, RebalanceProposalModel


class MfRailAdapter(ExecutionAdapter):
    """RTA / Mutual Fund rail adapter (BSE StAR MF v2.0 / MfAPIs / AssetPlus)."""

    def __init__(
        self,
        provider: str | None = None,
        *,
        dry_run: bool | None = None,
        execution_mode: str | None = None,
        bse_client: BseStarMfV2Client | None = None,
        mfapis_client: MfApisClient | None = None,
    ) -> None:
        super().__init__(dry_run=dry_run, execution_mode=execution_mode)
        self.provider = (provider or os.getenv("SIKKA_MF_PROVIDER") or "BSE_STAR_MF_V2").upper().strip()
        self._bse_client = bse_client
        self._mfapis_client = mfapis_client

    def _assert_mf_compliance(self, legs: list[ProposedLeg], client_context: dict[str, Any]) -> None:
        reg_mode = (client_context.get("regulatory_mode") or "").upper()
        plan_map: dict[str, str] = client_context.get("instrument_plans") or {}
        for leg in legs:
            plan = (plan_map.get(leg.instrument_id) or "").upper()
            if reg_mode == "DISTRIBUTOR" and plan == "DIRECT":
                raise ApprovalGateError(f"SEBI isolation: DISTRIBUTOR client cannot execute DIRECT scheme {leg.symbol}")
            if reg_mode == "ADVISORY" and plan == "REGULAR":
                raise ApprovalGateError(f"SEBI isolation: ADVISORY client cannot execute REGULAR scheme {leg.symbol}")

        if not self.dry_run:
            ucc = (client_context.get("ucc") or "").strip()
            kyc_status = (client_context.get("kyc_status") or "").upper()
            if not ucc or kyc_status != "VERIFIED":
                raise ApprovalGateError("Cannot submit UAT/LIVE MF batch without verified UCC and KYC.")

    def preview_order(self, leg: ProposedLeg, client_context: dict[str, Any]) -> dict[str, Any]:
        folio_map: dict[str, str] = client_context.get("folio_map") or {}
        return {
            "provider": self.provider,
            "execution_mode": self.execution_mode,
            "ucc": client_context.get("ucc", "UCC_PENDING"),
            "folio_number": folio_map.get(leg.instrument_id, "NEW_FOLIO"),
            "symbol": leg.symbol,
            "order_mode": "LUMPSUM" if leg.side == "BUY" else leg.side,
            "amount_inr": round(leg.quantity_or_amount, 2),
            "sequence_order": leg.sequence_order,
            "dry_run": self.dry_run,
        }

    def place_batch(
        self,
        proposal: RebalanceProposalModel,
        client_context: dict[str, Any],
    ) -> list[ExecutionOrderModel]:
        self.assert_proposal_approved(proposal)
        ordered_legs = sorted(proposal.proposed_legs, key=lambda l: l.sequence_order)
        self._assert_mf_compliance(ordered_legs, client_context)

        ucc = str(client_context.get("ucc") or "DRY_UCC")
        folio_map: dict[str, str] = client_context.get("folio_map") or {}
        reg_mode = str(client_context.get("regulatory_mode") or "DISTRIBUTOR")
        orders: list[ExecutionOrderModel] = []

        for leg in ordered_legs:
            if leg.execution_rail != "RTA_MF":
                raise ValueError(f"MfRailAdapter cannot execute rail {leg.execution_rail}")
            idem_key = f"{proposal.id}:{leg.sequence_order}:{leg.instrument_id}:{leg.side}"

            if self.dry_run:
                ext_id = f"DRY-MF-{self.provider}-{uuid.uuid4().hex[:8]}"
                status = "DRY_RUN_SUBMITTED"
            elif self.provider == "MFAPIS":
                client = self._mfapis_client or MfApisClient()
                res = client.place_order(leg, ucc, idem_key, folio_number=folio_map.get(leg.instrument_id))
                ext_id = str(res.get("order_id") or f"MFAPIS-{uuid.uuid4().hex[:8]}")
                status = "SUBMITTED"
            else:
                client = self._bse_client or BseStarMfV2Client(mode=self.execution_mode)
                res = client.place_order(
                    leg,
                    ucc,
                    idem_key,
                    regulatory_mode=reg_mode,
                    folio_number=folio_map.get(leg.instrument_id),
                )
                ext_id = str(res.get("order_id") or res.get("OrderId") or f"BSE-{uuid.uuid4().hex[:8]}")
                status = "SUBMITTED"

            orders.append(
                ExecutionOrderModel(
                    id=f"ord-{uuid.uuid4().hex[:12]}",
                    proposal_id=proposal.id,
                    idempotency_key=idem_key,
                    instrument_id=leg.instrument_id,
                    side=leg.side,
                    quantity_or_amount=leg.quantity_or_amount,
                    limit_price=None,
                    execution_rail="RTA_MF",
                    sequence_order=leg.sequence_order,
                    status=status,  # type: ignore[arg-type]
                    external_order_id=ext_id,
                )
            )
        return orders

    def get_order_status(self, external_order_id: str, client_context: dict[str, Any]) -> OrderStatusResult:
        if self.dry_run or external_order_id.startswith("DRY-"):
            return OrderStatusResult(
                external_order_id=external_order_id,
                status="FILLED",
                filled_qty_or_amount=0.0,
                message=f"{self.provider} dry-run status",
            )
        client = self._bse_client or BseStarMfV2Client(mode=self.execution_mode)
        res = client.get_order_status(external_order_id)
        return OrderStatusResult(
            external_order_id=external_order_id,
            status=str(res.get("status") or "SUBMITTED"),
            filled_qty_or_amount=float(res.get("allotted_units") or 0.0),
            message=str(res.get("message") or self.provider),
        )

    def sync_holdings(self, client_context: dict[str, Any]) -> list[SyncedHolding]:
        if not self.dry_run and self.provider == "MFAPIS" and client_context.get("ucc"):
            client = self._mfapis_client or MfApisClient()
            raw = client.sync_holdings(str(client_context["ucc"]))
        else:
            raw = client_context.get("mock_rta_holdings") or []
        return [
            SyncedHolding(
                instrument_id=str(h["instrument_id"]),
                symbol=str(h["symbol"]),
                isin=str(h["isin"]),
                quantity_or_units=float(h["units"]),
                avg_cost=float(h.get("avg_cost", 0.0)),
                folio_number=h.get("folio_number"),
            )
            for h in raw
        ]
