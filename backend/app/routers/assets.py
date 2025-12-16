from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload
from typing import List
from uuid import UUID
import uuid as uuid_module

from app.database import get_db
from app.models import SmartAsset, Canvas, AssetType, RiskLibrary, PreventionMeasure
from app.schemas import (
    SmartAssetCreate, SmartAssetResponse, SmartAssetUpdate,
    AssetFullDetailsResponse, AssetRisksUpdateRequest, AssetRiskItem,
    PreventionMeasureResponse, CustomRisk
)

router = APIRouter()


@router.post("/assets", response_model=SmartAssetResponse)
async def create_asset(
    asset_data: SmartAssetCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new smart asset on a canvas."""
    # Verify canvas exists
    result = await db.execute(select(Canvas).where(Canvas.id == asset_data.canvas_id))
    canvas = result.scalar_one_or_none()
    if not canvas:
        raise HTTPException(status_code=404, detail="Canvas not found")

    # Verify asset type exists
    result = await db.execute(select(AssetType).where(AssetType.id == asset_data.asset_type_id))
    asset_type = result.scalar_one_or_none()
    if not asset_type:
        raise HTTPException(status_code=404, detail="Asset type not found")

    # Create the asset with PostGIS point
    asset = SmartAsset(
        canvas_id=asset_data.canvas_id,
        asset_type_id=asset_data.asset_type_id,
        pos_x=asset_data.pos_x,
        pos_y=asset_data.pos_y,
        custom_influence_radius_meters=asset_data.custom_influence_radius_meters,
        asset_metadata=asset_data.asset_metadata or {},
        is_active=asset_data.is_active
    )

    # Set PostGIS geometry using raw SQL
    db.add(asset)
    await db.flush()

    # Update the geometry column
    await db.execute(
        text("""
            UPDATE smart_assets
            SET position = ST_SetSRID(ST_MakePoint(:x, :y), 0)
            WHERE id = :id
        """),
        {"x": asset_data.pos_x, "y": asset_data.pos_y, "id": asset.id}
    )

    await db.commit()

    # Reload with asset_type
    result = await db.execute(
        select(SmartAsset)
        .options(selectinload(SmartAsset.asset_type))
        .where(SmartAsset.id == asset.id)
    )
    return result.scalar_one()


@router.get("/canvases/{canvas_id}/assets", response_model=List[SmartAssetResponse])
async def list_canvas_assets(canvas_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get all assets for a specific canvas."""
    result = await db.execute(
        select(SmartAsset)
        .options(selectinload(SmartAsset.asset_type))
        .where(SmartAsset.canvas_id == canvas_id)
        .order_by(SmartAsset.created_at)
    )
    return result.scalars().all()


@router.get("/assets/{asset_id}", response_model=SmartAssetResponse)
async def get_asset(asset_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific asset."""
    result = await db.execute(
        select(SmartAsset)
        .options(selectinload(SmartAsset.asset_type))
        .where(SmartAsset.id == asset_id)
    )
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    return asset


@router.put("/assets/{asset_id}", response_model=SmartAssetResponse)
async def update_asset(
    asset_id: UUID,
    update_data: SmartAssetUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an asset (position, metadata, etc.)."""
    result = await db.execute(
        select(SmartAsset)
        .options(selectinload(SmartAsset.asset_type))
        .where(SmartAsset.id == asset_id)
    )
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    update_dict = update_data.model_dump(exclude_unset=True)

    # Update basic fields
    for field, value in update_dict.items():
        if field not in ['pos_x', 'pos_y']:
            setattr(asset, field, value)

    # Update position if provided
    if 'pos_x' in update_dict or 'pos_y' in update_dict:
        new_x = update_dict.get('pos_x', asset.pos_x)
        new_y = update_dict.get('pos_y', asset.pos_y)

        asset.pos_x = new_x
        asset.pos_y = new_y

        # Update PostGIS geometry
        await db.execute(
            text("""
                UPDATE smart_assets
                SET position = ST_SetSRID(ST_MakePoint(:x, :y), 0)
                WHERE id = :id
            """),
            {"x": new_x, "y": new_y, "id": asset_id}
        )

    await db.commit()
    await db.refresh(asset)

    return asset


@router.delete("/assets/{asset_id}")
async def delete_asset(asset_id: UUID, db: AsyncSession = Depends(get_db)):
    """Delete an asset."""
    result = await db.execute(select(SmartAsset).where(SmartAsset.id == asset_id))
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    await db.delete(asset)
    await db.commit()

    return {"message": "Asset deleted successfully"}


@router.post("/assets/{asset_id}/move", response_model=SmartAssetResponse)
async def move_asset(
    asset_id: UUID,
    pos_x: float,
    pos_y: float,
    db: AsyncSession = Depends(get_db)
):
    """Quick endpoint to move an asset to new coordinates."""
    result = await db.execute(
        select(SmartAsset)
        .options(selectinload(SmartAsset.asset_type))
        .where(SmartAsset.id == asset_id)
    )
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    asset.pos_x = pos_x
    asset.pos_y = pos_y

    # Update PostGIS geometry
    await db.execute(
        text("""
            UPDATE smart_assets
            SET position = ST_SetSRID(ST_MakePoint(:x, :y), 0)
            WHERE id = :id
        """),
        {"x": pos_x, "y": pos_y, "id": asset_id}
    )

    await db.commit()
    await db.refresh(asset)

    return asset


def _calculate_risk_level(severity: int, probability: int) -> str:
    """Calculate risk level from severity and probability."""
    r = severity * probability
    if r >= 12:
        return "critical"
    elif r >= 8:
        return "high"
    elif r >= 4:
        return "medium"
    return "low"


@router.get("/assets/{asset_id}/full-details", response_model=AssetFullDetailsResponse)
async def get_asset_full_details(asset_id: UUID, db: AsyncSession = Depends(get_db)):
    """
    Get complete asset details including all risks from the Knowledge Graph.
    This endpoint returns:
    - Basic asset info
    - All risks from the asset type template (with their active/inactive status)
    - Prevention measures for each risk
    - Custom risks added by user
    - Summary statistics
    """
    # Load asset with asset_type and its risks (with prevention measures)
    result = await db.execute(
        select(SmartAsset)
        .options(
            selectinload(SmartAsset.asset_type)
            .selectinload(AssetType.risks)
            .selectinload(RiskLibrary.prevention_measures)
        )
        .where(SmartAsset.id == asset_id)
    )
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Get asset's current risk configuration
    active_risks_config = asset.active_risks or {}
    custom_risks_data = asset.custom_risks or []

    # Build template risks list
    template_risks = []
    if asset.asset_type and asset.asset_type.risks:
        for risk in asset.asset_type.risks:
            # Get config for this risk (if user has configured it)
            risk_config = active_risks_config.get(risk.code, {})

            # Determine if risk is active (default: True for template risks)
            is_active = risk_config.get("is_active", True)

            # Get effective severity/probability (use override if set, else default)
            severity = risk_config.get("severity_override") or risk.default_severity
            probability = risk_config.get("probability_override") or risk.default_probability

            # Calculate risk level
            risk_level = _calculate_risk_level(severity, probability)

            # Build measures list
            measures = []
            for m in risk.prevention_measures:
                measures.append(PreventionMeasureResponse(
                    code=m.code,
                    description=m.description,
                    measure_type=m.measure_type.value if m.measure_type else "N/A",
                    mandatory=m.mandatory,
                    implementation_details=m.implementation_details,
                    frequency=m.frequency
                ))

            template_risks.append(AssetRiskItem(
                code=risk.code,
                title=risk.title,
                category=risk.category,
                is_active=is_active,
                severity=severity,
                probability=probability,
                risk_level=risk_level,
                legal_reference=risk.legal_reference,
                measures=measures,
                notes=risk_config.get("notes")
            ))

    # Build custom risks list
    custom_risks = [CustomRisk(**cr) for cr in custom_risks_data]

    # Calculate summary stats
    total_risks = len(template_risks) + len(custom_risks)
    active_template = [r for r in template_risks if r.is_active]
    active_risks_count = len(active_template) + len(custom_risks)

    critical_count = sum(1 for r in active_template if r.risk_level == "critical")
    critical_count += sum(1 for cr in custom_risks if _calculate_risk_level(cr.severity, cr.probability) == "critical")

    high_count = sum(1 for r in active_template if r.risk_level == "high")
    high_count += sum(1 for cr in custom_risks if _calculate_risk_level(cr.severity, cr.probability) == "high")

    # Determine display name
    display_name = asset.custom_name or (asset.asset_type.name if asset.asset_type else "Asset")

    return AssetFullDetailsResponse(
        id=asset.id,
        canvas_id=asset.canvas_id,
        asset_type_id=asset.asset_type_id,
        pos_x=asset.pos_x,
        pos_y=asset.pos_y,
        custom_influence_radius_meters=asset.custom_influence_radius_meters,
        asset_metadata=asset.asset_metadata,
        is_active=asset.is_active,
        created_at=asset.created_at,
        updated_at=asset.updated_at,
        asset_type=asset.asset_type,
        custom_name=asset.custom_name,
        display_name=display_name,
        template_risks=template_risks,
        custom_risks=custom_risks,
        total_risks=total_risks,
        active_risks_count=active_risks_count,
        critical_risks_count=critical_count,
        high_risks_count=high_count
    )


@router.put("/assets/{asset_id}/risks", response_model=AssetFullDetailsResponse)
async def update_asset_risks(
    asset_id: UUID,
    update_data: AssetRisksUpdateRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Update asset risk configuration.
    Allows enabling/disabling template risks, overriding severity/probability,
    and adding custom risks.
    """
    result = await db.execute(
        select(SmartAsset)
        .options(selectinload(SmartAsset.asset_type))
        .where(SmartAsset.id == asset_id)
    )
    asset = result.scalar_one_or_none()

    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    # Update active_risks configuration
    active_risks_dict = {}
    for risk_code, config in update_data.active_risks.items():
        active_risks_dict[risk_code] = {
            "is_active": config.is_active,
            "severity_override": config.severity_override,
            "probability_override": config.probability_override,
            "notes": config.notes
        }
    asset.active_risks = active_risks_dict

    # Update custom risks (ensure each has an ID)
    custom_risks_list = []
    for cr in update_data.custom_risks:
        cr_dict = cr.model_dump()
        if not cr_dict.get("id"):
            cr_dict["id"] = str(uuid_module.uuid4())
        custom_risks_list.append(cr_dict)
    asset.custom_risks = custom_risks_list

    # Update custom name if provided
    if update_data.custom_name is not None:
        asset.custom_name = update_data.custom_name

    # Update custom radius if provided
    if update_data.custom_influence_radius_meters is not None:
        asset.custom_influence_radius_meters = update_data.custom_influence_radius_meters

    await db.commit()

    # Return full details
    return await get_asset_full_details(asset_id, db)
