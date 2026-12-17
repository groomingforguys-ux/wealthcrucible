"""DematBrokerAdapter for non-custodial Indian broker execution (DhanHQ v2 / Zerodha Kite)."""

from __future__ import annotations

import uuid
from typing import Any

from src.three_baskets.execution.base import (
    ApprovalGateError,
    ExecutionAdapter,
    OrderStatusResult,
    SyncedHolding,
)
from src.three_baskets.execution.providers.dhan_provider import DhanProviderClient
from src.three_baskets.execution.providers.zerodha_provider import ZerodhaProviderClient
from src.three_baskets.models import ExecutionOrderModel, ProposedLeg, RebalanceProposalModel


class DematBrokerAdapter(ExecutionAdapter):
    """Non-custodial Indian Demat broker adapter (DhanHQ v2 / Zerodha Kite)."""

    def __init__(
        self,
        broker: str = "DHAN",
        *,
        dry_run: bool | None = None,
        execution_mode: str | None = None,
        dhan_client: DhanProviderClient | None = None,
        zerodha_client: ZerodhaProviderClient | None = None,
    ) -> None:
        super().__init__(dry_run=dry_run, execution_mode=execution_mode)
        self.broker = broker.upper().strip()
        self._dhan_client = dhan_client
        self._zerodha_client = zerodha_client

    def preview_order(self, leg: ProposedLeg, client_context: dict[str, Any]) -> dict[str, Any]:
        return {
            "broker": self.broker,
            "execution_mode": self.execution_mode,
            "exchange": "NSE",
            "symbol": leg.symbol,
            "transaction_type": leg.side,
            "quantity": int(leg.quantity_or_amount),
            "order_type": "LIMIT" if leg.limit_price else "MARKET",
            "limit_price": leg.limit_price,
            "product": "CNC",
            "sequence_order": leg.sequence_order,
            "one_click_approval_required": True,
            "client_id": client_context.get("client_id"),
            "dry_run": self.dry_run,
        }

    def place_batch(
        self,
        proposal: RebalanceProposalModel,
        client_context: dict[str, Any],
    ) -> list[ExecutionOrderModel]:
        self.assert_proposal_approved(proposal)
        ordered_legs = sorted(proposal.proposed_legs, key=lambda l: l.sequence_order)

        # Enforce strict sell-before-buy sequencing
        seen_buy = False
        for leg in ordered_legs:
            if leg.execution_rail != "DEMAT_EXCHANGE":
                raise ValueError(f"DematBrokerAdapter cannot execute rail {leg.execution_rail}")
            if leg.side == "BUY":
                seen_buy = True
            elif leg.side == "SELL" and seen_buy:
                raise ValueError("Sell-before-buy sequencing violated in proposed_legs")

        if not self.dry_run and not client_context.get("access_token"):
            raise ApprovalGateError(f"Cannot submit {self.execution_mode} Demat orders without broker access_token.")

        orders: list[ExecutionOrderModel] = []
        broker_cid = str(client_context.get("broker_client_id") or client_context.get("client_id") or "")
        access_token = str(client_context.get("access_token") or "")

        for leg in ordered_legs:
            idem_key = f"{proposal.id}:{leg.sequence_order}:{leg.instrument_id}:{leg.side}"
            if self.dry_run:
                ext_id = f"DRY-DEMAT-{self.broker}-{uuid.uuid4().hex[:8]}"
                status = "DRY_RUN_SUBMITTED"
            elif self.broker == "ZERODHA":
                z_client = self._zerodha_client or ZerodhaProviderClient()
                res = z_client.place_order(leg, access_token=access_token, tag=idem_key)
                ext_id = str((res.get("data") or {}).get("order_id") or res.get("order_id") or f"KITE-{uuid.uuid4().hex[:8]}")
                status = "SUBMITTED"
            else:
                d_client = self._dhan_client or DhanProviderClient()
                res = d_client.place_order(
                    leg,
                    client_id=broker_cid,
                    access_token=access_token,
                    correlation_id=idem_key,
                )
                ext_id = str(res.get("orderId") or f"DHAN-{uuid.uuid4().hex[:8]}")
                status = "SUBMITTED"

            orders.append(
                ExecutionOrderModel(
                    id=f"ord-{uuid.uuid4().hex[:12]}",
                    proposal_id=proposal.id,
                    idempotency_key=idem_key,
                    instrument_id=leg.instrument_id,
                    side=leg.side,
                    quantity_or_amount=leg.quantity_or_amount,
                    limit_price=leg.limit_price,
                    execution_rail="DEMAT_EXCHANGE",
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
                message=f"{self.broker} dry-run status check",
            )
        if self.broker == "DHAN":
            d_client = self._dhan_client or DhanProviderClient()
            res = d_client.get_order_status(
                external_order_id,
                client_id=str(client_context.get("broker_client_id") or ""),
                access_token=str(client_context.get("access_token") or ""),
            )
            return OrderStatusResult(
                external_order_id=external_order_id,
                status=str(res.get("orderStatus") or "SUBMITTED"),
                filled_qty_or_amount=float(res.get("filledQty") or 0.0),
                message=f"{self.broker} live status",
            )
        return OrderStatusResult(
            external_order_id=external_order_id,
            status="SUBMITTED",
            filled_qty_or_amount=0.0,
            message=f"{self.broker} live status",
        )

    def sync_holdings(self, client_context: dict[str, Any]) -> list[SyncedHolding]:
        raw = client_context.get("mock_holdings") or []
        return [
            SyncedHolding(
                instrument_id=str(h["instrument_id"]),
                symbol=str(h["symbol"]),
                isin=str(h["isin"]),
                quantity_or_units=float(h["quantity"]),
                avg_cost=float(h.get("avg_cost", 0.0)),
            )
            for h in raw
        ]
