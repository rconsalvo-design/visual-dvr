from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload
from typing import List
from uuid import UUID

from app.database import get_db
from app.models import SmartAsset, Canvas, AssetType, InterferenceLog
from app.schemas import ProximityCheckResponse, ProximityAlert, InterferenceResponse

router = APIRouter()


@router.get("/canvases/{canvas_id}/check-proximity", response_model=ProximityCheckResponse)
async def check_proximity(
    canvas_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Check for proximity alerts between all assets on a canvas.
    Uses PostGIS ST_DWithin for efficient spatial queries.
    Returns list of interference alerts.
    """
    # Verify canvas exists and get scale
    result = await db.execute(select(Canvas).where(Canvas.id == canvas_id))
    canvas = result.scalar_one_or_none()

    if not canvas:
        raise HTTPException(status_code=404, detail="Canvas not found")

    if not canvas.scale_px_per_meter:
        raise HTTPException(
            status_code=400,
            detail="Canvas not calibrated. Please set the scale first."
        )

    scale = canvas.scale_px_per_meter

    # Query for proximity using PostGIS
    # This finds all pairs where an asset with influence radius > 0
    # is within range of another asset (especially "human" type)
    query = text("""
        WITH asset_data AS (
            SELECT
                sa.id,
                sa.pos_x,
                sa.pos_y,
                sa.position,
                at.name as asset_name,
                at.icon_name,
                at.risk_categories,
                COALESCE(sa.custom_influence_radius_meters, at.default_influence_radius_meters) as influence_radius
            FROM smart_assets sa
            JOIN asset_types at ON sa.asset_type_id = at.id
            WHERE sa.canvas_id = :canvas_id AND sa.is_active = true
        )
        SELECT
            source.id as source_id,
            source.asset_name as source_name,
            source.risk_categories as source_risks,
            source.influence_radius as source_radius,
            target.id as target_id,
            target.asset_name as target_name,
            ST_Distance(source.position, target.position) as distance_pixels,
            ST_Distance(source.position, target.position) / :scale as distance_meters
        FROM asset_data source
        JOIN asset_data target ON source.id != target.id
        WHERE source.influence_radius > 0
          AND ST_DWithin(
              source.position,
              target.position,
              source.influence_radius * :scale
          )
        ORDER BY distance_meters ASC
    """)

    result = await db.execute(query, {"canvas_id": canvas_id, "scale": scale})
    rows = result.fetchall()

    alerts = []
    for row in rows:
        # Determine risk type from source asset's categories
        risk_categories = row.source_risks or []
        risk_type = risk_categories[0] if risk_categories else "proximity"

        # Determine risk level based on distance
        distance_ratio = row.distance_meters / row.source_radius if row.source_radius > 0 else 1
        if distance_ratio < 0.3:
            risk_level = "critical"
        elif distance_ratio < 0.6:
            risk_level = "high"
        elif distance_ratio < 0.8:
            risk_level = "medium"
        else:
            risk_level = "low"

        alert = ProximityAlert(
            source_asset_id=row.source_id,
            source_asset_name=row.source_name,
            affected_asset_id=row.target_id,
            affected_asset_name=row.target_name,
            risk_type=risk_type,
            risk_level=risk_level,
            distance_meters=round(row.distance_meters, 2),
            distance_pixels=round(row.distance_pixels, 2),
            message=f"{row.target_name} is within {row.source_radius}m influence zone of {row.source_name}"
        )
        alerts.append(alert)

    return ProximityCheckResponse(alerts=alerts, total_alerts=len(alerts))


@router.post("/canvases/{canvas_id}/log-interference")
async def log_interference(
    canvas_id: UUID,
    source_asset_id: UUID,
    affected_asset_id: UUID,
    risk_type: str,
    risk_level: str = "medium",
    distance_meters: float = None,
    dvr_description: str = None,
    db: AsyncSession = Depends(get_db)
):
    """Log an interference event for DVR generation."""
    # Verify canvas exists
    result = await db.execute(select(Canvas).where(Canvas.id == canvas_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Canvas not found")

    # Create interference log
    log = InterferenceLog(
        canvas_id=canvas_id,
        source_asset_id=source_asset_id,
        affected_asset_id=affected_asset_id,
        risk_type=risk_type,
        risk_level=risk_level,
        distance_meters=distance_meters,
        dvr_description=dvr_description
    )

    db.add(log)
    await db.commit()
    await db.refresh(log)

    return {"message": "Interference logged", "id": str(log.id)}


@router.get("/canvases/{canvas_id}/interference-logs", response_model=List[InterferenceResponse])
async def get_interference_logs(
    canvas_id: UUID,
    include_resolved: bool = False,
    db: AsyncSession = Depends(get_db)
):
    """Get all interference logs for a canvas."""
    query = select(InterferenceLog).where(InterferenceLog.canvas_id == canvas_id)

    if not include_resolved:
        query = query.where(InterferenceLog.resolved_at.is_(None))

    query = query.order_by(InterferenceLog.detected_at.desc())

    result = await db.execute(query)
    return result.scalars().all()
