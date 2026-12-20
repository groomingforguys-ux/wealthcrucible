"""
Versioned JSONL Store for Furnace One Layer 2 Supply-Chain Graph (`src/furnace/graph/graph_store.py`).

Enforces strict point-in-time filtering (`effective_from <= as_of_date`) and
ships ONLY unverified skeleton taxonomy mappings (ticker -> sector -> known
macro proxy series, with all numeric COGS/lag/elasticity fields set to `None`).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from src.furnace.graph.schema import (
    CostDriverEdge,
    EvidenceCitation,
    StarterSector,
    SupplyChainEntity,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_GRAPH_DIR = REPO_ROOT / "data" / "furnace_graph"
SKELETON_DATE = date(2005, 1, 1)

# Skeleton taxonomy ONLY — NO numeric COGS/lag/elasticity fabricated from memory.
STARTER_SECTOR_TAXONOMY: dict[StarterSector, dict] = {
    "PAINTS_CHEMICALS": {
        "display_name": "Paints & Specialty Chemicals",
        "tickers": ["NSE:ASIANPAINT", "NSE:PIDILITIND", "NSE:BERGEPAINT"],
        "proxy_drivers": [
            ("CRUDE_DERIVATIVE_SOLVENTS_MONOMERS", "BRENT_CRUDE", "NEGATIVE_MARGIN"),
            ("FX_IMPORTED_RAW_MATERIALS", "USD_INR", "NEGATIVE_MARGIN"),
        ],
    },
    "BANKS_NBFC": {
        "display_name": "Banks & NBFCs",
        "tickers": ["NSE:HDFCBANK", "NSE:ICICIBANK", "NSE:SBIN", "NSE:AXISBANK", "NSE:KOTAKBANK", "NSE:BAJFINANCE", "NSE:CHOLAFIN"],
        "proxy_drivers": [
            ("DOMESTIC_POLICY_AND_FUNDING_RATES", "INDIA_10Y", "MIXED"),
            ("GLOBAL_DOLLAR_LIQUIDITY", "US_10Y", "NEGATIVE_MARGIN"),
            ("FX_AND_FOREIGN_FLOWS", "USD_INR", "NEGATIVE_MARGIN"),
        ],
    },
    "IT_SERVICES": {
        "display_name": "IT Services",
        "tickers": ["NSE:TCS", "NSE:INFY", "NSE:HCLTECH", "NSE:WIPRO", "NSE:TECHM", "NSE:PERSISTENT", "NSE:MPHASIS"],
        "proxy_drivers": [
            ("USD_REVENUE_TRANSLATION", "USD_INR", "POSITIVE_MARGIN"),
            ("US_ENTERPRISE_RATE_SENSITIVITY", "US_10Y", "NEGATIVE_MARGIN"),
            ("US_EQUITY_TECH_CYCLE", "SP500", "POSITIVE_MARGIN"),
        ],
    },
    "AUTOS_OMC": {
        "display_name": "Autos & Oil Marketing Companies",
        "tickers": ["NSE:MARUTI", "NSE:M&M", "NSE:BAJAJ-AUTO", "NSE:EICHERMOT", "NSE:TVSMOTOR", "NSE:BPCL", "NSE:IOC", "NSE:ONGC"],
        "proxy_drivers": [
            ("CRUDE_FUEL_AND_FEEDSTOCK", "BRENT_CRUDE", "MIXED"),
            ("INDUSTRIAL_METALS_INPUTS", "COPPER", "NEGATIVE_MARGIN"),
            ("DOMESTIC_FINANCING_RATES", "INDIA_10Y", "NEGATIVE_MARGIN"),
        ],
    },
    "REAL_ESTATE_REITS": {
        "display_name": "Real Estate & REITs",
        "tickers": ["NSE:DLF", "NSE:GODREJPROP"],
        "proxy_drivers": [
            ("DURATION_AND_CAP_RATE_SENSITIVITY", "INDIA_10Y", "NEGATIVE_MARGIN"),
            ("CONSTRUCTION_COMMODITIES", "COPPER", "NEGATIVE_MARGIN"),
        ],
    },
}


def build_skeleton_entities() -> list[SupplyChainEntity]:
    """Create UNVERIFIED skeleton entities for the 5 starter sectors."""
    entities: list[SupplyChainEntity] = []
    for sector, spec in STARTER_SECTOR_TAXONOMY.items():
        drivers = [
            CostDriverEdge(
                input_name=inp,
                proxy_series=proxy,
                direction=direction,  # type: ignore[arg-type]
                evidence=EvidenceCitation(verification_status="UNVERIFIED"),
            )
            for inp, proxy, direction in spec["proxy_drivers"]
        ]
        # Sector node
        entities.append(
            SupplyChainEntity(
                entity_id=f"SECTOR:{sector}",
                display_name=spec["display_name"],
                sector=sector,
                effective_from=SKELETON_DATE,
                cost_drivers=drivers,
                verification_status="UNVERIFIED",
            )
        )
        # Constituent entity nodes
        for ticker in spec["tickers"]:
            entities.append(
                SupplyChainEntity(
                    entity_id=ticker,
                    display_name=ticker.split(":", 1)[-1],
                    sector=sector,
                    effective_from=SKELETON_DATE,
                    cost_drivers=drivers,
                    verification_status="UNVERIFIED",
                )
            )
    return entities


class GraphStore:
    """Versioned JSONL store enforcing strict point-in-time (`effective_from <= as_of_date`)."""

    def __init__(self, graph_dir: Path | str | None = None, auto_seed: bool = True) -> None:
        self.graph_dir = Path(graph_dir) if graph_dir is not None else DEFAULT_GRAPH_DIR
        self.skeleton_path = self.graph_dir / "skeleton_taxonomy.jsonl"
        self.verified_path = self.graph_dir / "verified_edges.jsonl"
        if auto_seed and not self.skeleton_path.exists():
            self.seed_skeleton()

    def seed_skeleton(self) -> int:
        self.graph_dir.mkdir(parents=True, exist_ok=True)
        entities = build_skeleton_entities()
        with self.skeleton_path.open("w", encoding="utf-8") as fh:
            for ent in entities:
                fh.write(ent.model_dump_json() + "\n")
        return len(entities)

    def add_entity(self, entity: SupplyChainEntity) -> None:
        """Persist a validated SupplyChainEntity (verified or unverified)."""
        self.graph_dir.mkdir(parents=True, exist_ok=True)
        target = (
            self.verified_path
            if entity.verification_status == "VERIFIED_FILING"
            else self.skeleton_path
        )
        with target.open("a", encoding="utf-8") as fh:
            fh.write(entity.model_dump_json() + "\n")

    def _load_all(self) -> list[SupplyChainEntity]:
        entities: list[SupplyChainEntity] = []
        for path in (self.skeleton_path, self.verified_path):
            if not path.exists():
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                entities.append(SupplyChainEntity.model_validate(json.loads(line)))
        return entities

    def query_graph(
        self,
        entity_or_sector: str,
        as_of_date: date,
        verified_only: bool = False,
        exclude_anecdotes: bool = True,
    ) -> list[SupplyChainEntity]:
        """Return matching entities with `effective_from <= as_of_date`.

        When `exclude_anecdotes=True`, backward-looking historical anecdotes
        (`is_historical_anecdote=True`) are stripped from `cost_drivers`.
        """
        q = entity_or_sector.upper().strip()
        matches: list[SupplyChainEntity] = []
        for ent in self._load_all():
            if ent.effective_from > as_of_date:
                continue
            if verified_only and ent.verification_status != "VERIFIED_FILING":
                continue
            if (
                ent.entity_id.upper() == q
                or ent.entity_id.upper().endswith(f":{q}")
                or ent.sector.upper() == q
                or q in ent.display_name.upper()
            ):
                if exclude_anecdotes and ent.cost_drivers:
                    active_drivers = [d for d in ent.cost_drivers if not d.is_historical_anecdote]
                    if not active_drivers and verified_only:
                        continue
                    ent = ent.model_copy(update={"cost_drivers": active_drivers})
                matches.append(ent)

        # Latest effective_from first, verified edges prioritized
        matches.sort(
            key=lambda e: (e.verification_status == "VERIFIED_FILING", e.effective_from),
            reverse=True,
        )
        return matches
