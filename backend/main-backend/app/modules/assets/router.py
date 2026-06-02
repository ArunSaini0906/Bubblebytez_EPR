from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models import Asset, User, UserRole
from app.modules.realtime.router import publish_realtime_event
from app.modules.tenant import resolve_school_id


router = APIRouter(prefix="/assets", tags=["assets"])
ASSET_ROLES = (UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.PRINCIPAL, UserRole.MANAGEMENT, UserRole.STAFF)
ASSET_WRITE_ROLES = (UserRole.ADMIN, UserRole.PRINCIPAL)


def _money(value: object) -> float:
    if value is None:
        return 0.0
    if isinstance(value, Decimal):
        return float(value)
    return float(value)


def _asset_record(asset: Asset) -> dict:
    return {
        "id": asset.id,
        "schoolId": asset.school_id,
        "assetTag": asset.asset_tag,
        "name": asset.name,
        "category": asset.category,
        "location": asset.location,
        "purchaseDate": asset.purchase_date.isoformat() if asset.purchase_date else None,
        "purchaseCost": _money(asset.purchase_cost),
        "currentValue": _money(asset.current_value),
        "depreciationRate": asset.depreciation_rate,
        "lifecycleStatus": asset.lifecycle_status,
        "utilizationPercent": round(float(asset.utilization_percent or 0), 2),
        "maintenanceDueOn": asset.maintenance_due_on.isoformat() if asset.maintenance_due_on else None,
        "lastMaintenanceOn": asset.last_maintenance_on.isoformat() if asset.last_maintenance_on else None,
        "maintenanceAlert": bool(asset.maintenance_due_on and asset.maintenance_due_on <= date.today()),
    }


@router.get("")
def list_assets(
    school_id: int | None = None,
    category: str | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ASSET_ROLES)),
) -> list[dict]:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    query = (
        select(Asset)
        .where(Asset.school_id == scoped_school_id, Asset.deleted_at.is_(None))
        .order_by(Asset.category, Asset.name)
    )
    if category:
        query = query.where(Asset.category == category)
    if status_filter:
        query = query.where(Asset.lifecycle_status == status_filter)
    return [_asset_record(asset) for asset in db.scalars(query).all()]


@router.get("/analytics")
def asset_analytics(
    school_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ASSET_ROLES)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, school_id)
    category_rows = db.execute(
        select(
            Asset.category,
            func.count(Asset.id),
            func.coalesce(func.sum(Asset.purchase_cost), 0),
            func.coalesce(func.sum(Asset.current_value), 0),
            func.coalesce(func.avg(Asset.utilization_percent), 0),
        )
        .where(Asset.school_id == scoped_school_id, Asset.deleted_at.is_(None))
        .group_by(Asset.category)
        .order_by(Asset.category)
    ).all()
    status_rows = db.execute(
        select(Asset.lifecycle_status, func.count(Asset.id))
        .where(Asset.school_id == scoped_school_id, Asset.deleted_at.is_(None))
        .group_by(Asset.lifecycle_status)
    ).all()
    maintenance_rows = db.scalars(
        select(Asset)
        .where(
            Asset.school_id == scoped_school_id,
            Asset.deleted_at.is_(None),
            Asset.maintenance_due_on.is_not(None),
            Asset.maintenance_due_on <= date.today(),
        )
        .order_by(Asset.maintenance_due_on)
        .limit(12)
    ).all()
    total_cost = sum(_money(cost) for _, _, cost, _, _ in category_rows)
    total_value = sum(_money(value) for _, _, _, value, _ in category_rows)
    return {
        "schoolId": scoped_school_id,
        "totals": {
            "assets": sum(int(count) for _, count, _, _, _ in category_rows),
            "purchaseCost": round(total_cost, 2),
            "currentValue": round(total_value, 2),
            "depreciation": round(total_cost - total_value, 2),
            "maintenanceAlerts": len(maintenance_rows),
        },
        "categoryBreakdown": [
            {
                "category": category,
                "count": int(count),
                "purchaseCost": round(_money(cost), 2),
                "currentValue": round(_money(value), 2),
                "averageUtilization": round(float(utilization or 0), 2),
            }
            for category, count, cost, value, utilization in category_rows
        ],
        "lifecycleStatus": [{"status": status_value, "count": int(count)} for status_value, count in status_rows],
        "maintenanceAlerts": [_asset_record(asset) for asset in maintenance_rows],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(*ASSET_WRITE_ROLES)),
) -> dict:
    scoped_school_id = resolve_school_id(db, current_user, payload.get("school_id") or payload.get("schoolId"))
    asset_tag = str(payload.get("assetTag") or payload.get("asset_tag") or "").strip()
    if not asset_tag:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="assetTag is required")
    if db.scalar(select(Asset.id).where(Asset.asset_tag == asset_tag)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Asset tag already exists")
    purchase_cost = _money(payload.get("purchaseCost") or payload.get("purchase_cost"))
    purchase_date = payload.get("purchaseDate") or payload.get("purchase_date")
    maintenance_due_on = payload.get("maintenanceDueOn") or payload.get("maintenance_due_on")
    asset = Asset(
        school_id=scoped_school_id,
        asset_tag=asset_tag,
        name=str(payload.get("name") or asset_tag),
        category=str(payload.get("category") or "Equipment"),
        location=payload.get("location"),
        purchase_date=date.fromisoformat(purchase_date) if purchase_date else None,
        purchase_cost=purchase_cost,
        current_value=_money(payload.get("currentValue") or payload.get("current_value") or purchase_cost),
        depreciation_rate=float(payload.get("depreciationRate") or payload.get("depreciation_rate") or 0.1),
        lifecycle_status=str(payload.get("lifecycleStatus") or payload.get("lifecycle_status") or "active").lower(),
        utilization_percent=float(payload.get("utilizationPercent") or payload.get("utilization_percent") or 0),
        maintenance_due_on=date.fromisoformat(maintenance_due_on) if maintenance_due_on else None,
        metadata_json={"source": "asset_api"},
    )
    db.add(asset)
    db.flush()
    publish_realtime_event(
        db,
        school_id=scoped_school_id,
        event_type="asset.created",
        channel="operations",
        payload={"assetId": asset.id, "category": asset.category, "status": asset.lifecycle_status},
        actor_user=current_user,
    )
    db.commit()
    return _asset_record(asset)
