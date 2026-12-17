"""Pluggable Execution Adapter Layer for Demat & RTA MF rails."""

from src.three_baskets.execution.base import (
    ApprovalGateError,
    ExecutionAdapter,
    OrderPreview,
    OrderStatusResult,
    SyncedHolding,
)
from src.three_baskets.execution.demat_adapter import DematBrokerAdapter
from src.three_baskets.execution.mf_adapter import MfRailAdapter

__all__ = [
    "ApprovalGateError",
    "DematBrokerAdapter",
    "ExecutionAdapter",
    "MfRailAdapter",
    "OrderPreview",
    "OrderStatusResult",
    "SyncedHolding",
]
