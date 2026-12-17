"""Master Sheet Sync Bridge — Draft-Only Import into basket_versions."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import date

import httpx
from sqlalchemy.orm import Session

from src.three_baskets.db_models import (
    BasketConstituentORM,
    BasketORM,
    BasketVersionORM,
    InstrumentORM,
)
from src.three_baskets.models import (
    BasketConstituentModel,
    BasketModel,
    InstrumentMetadata,
    InstrumentModel,
    validate_version_publish_invariants,
)


def create_draft_version_from_csv(
    db: Session,
    basket_slug: str,
    csv_text: str,
    *,
    rationale: str = "Imported from Master Sheet",
    effective_from: date | None = None,
) -> BasketVersionORM:
    """Parse CSV rows (isin,sleeve,target_weight_bps[,min_weight_bps,max_weight_bps]),
    validate every ISIN, exact 10000 bps sum, and rail/plan homogeneity,
    and write a NEW DRAFT basket_version (never auto-publishes).
    """
    basket_orm = db.query(BasketORM).filter(BasketORM.slug == basket_slug).first()
    if basket_orm is None:
        raise ValueError(f"Unknown basket slug: {basket_slug}")

    basket_model = BasketModel.model_validate(basket_orm)
    instruments_by_isin = {
        inst.isin: InstrumentModel(
            id=inst.id,
            isin=inst.isin,
            symbol=inst.symbol,
            amfi_code=inst.amfi_code,
            name=inst.name,
            asset_class=inst.asset_class,
            execution_rail=inst.execution_rail,
            plan_type=inst.plan_type,
            metadata=InstrumentMetadata(**(inst.metadata_json or {})),
        )
        for inst in db.query(InstrumentORM).all()
    }
    instruments_by_id = {m.id: m for m in instruments_by_isin.values()}

    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    constituents: list[BasketConstituentModel] = []
    for row in reader:
        isin = (row.get("isin") or "").strip()
        if not isin:
            continue
        inst = instruments_by_isin.get(isin)
        if inst is None:
            raise ValueError(f"Master Sheet error: unknown ISIN {isin}")
        sleeve = (row.get("sleeve") or "CORE").strip()
        target_bps = int(row["target_weight_bps"])
        min_bps = int(row.get("min_weight_bps") or 0)
        max_bps = int(row.get("max_weight_bps") or 10000)
        constituents.append(
            BasketConstituentModel(
                instrument_id=inst.id,
                sleeve=sleeve,
                target_weight_bps=target_bps,
                min_weight_bps=min_bps,
                max_weight_bps=max_bps,
            )
        )

    # Validate exact 10,000 bps sum and rail/plan homogeneity before creating draft
    validate_version_publish_invariants(basket_model, constituents, instruments_by_id)

    max_ver = (
        db.query(BasketVersionORM)
        .filter(BasketVersionORM.basket_id == basket_orm.id)
        .order_by(BasketVersionORM.version_number.desc())
        .first()
    )
    next_ver_num = (max_ver.version_number + 1) if max_ver else 1
    version_id = f"{basket_orm.id}-v{next_ver_num}-{uuid.uuid4().hex[:6]}"

    draft = BasketVersionORM(
        id=version_id,
        basket_id=basket_orm.id,
        version_number=next_ver_num,
        status="DRAFT",
        rationale=rationale,
        effective_from=effective_from or date.today(),
        published_at=None,
    )
    db.add(draft)
    for c in constituents:
        db.add(
            BasketConstituentORM(
                id=f"{version_id}-{c.instrument_id}",
                version_id=version_id,
                instrument_id=c.instrument_id,
                sleeve=c.sleeve,
                target_weight_bps=c.target_weight_bps,
                min_weight_bps=c.min_weight_bps,
                max_weight_bps=c.max_weight_bps,
            )
        )
    db.commit()
    db.refresh(draft)
    return draft


def sync_master_sheet_url(
    db: Session,
    basket_slug: str,
    sheet_csv_url: str,
    *,
    rationale: str = "Synced from Google Sheet CSV",
) -> BasketVersionORM:
    """Fetch CSV export from Google Sheets and create a DRAFT basket_version."""
    resp = httpx.get(sheet_csv_url, timeout=15.0, follow_redirects=True)
    resp.raise_for_status()
    return create_draft_version_from_csv(db, basket_slug, resp.text, rationale=rationale)
