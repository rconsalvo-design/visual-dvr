from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from uuid import UUID

from app.database import get_db
from app.models import AssetType
from app.schemas import AssetTypeCreate, AssetTypeResponse

router = APIRouter()


@router.get("/asset-types", response_model=List[AssetTypeResponse])
async def list_asset_types(db: AsyncSession = Depends(get_db)):
    """List all available asset types."""
    result = await db.execute(
        select(AssetType).order_by(AssetType.name)
    )
    return result.scalars().all()


@router.get("/asset-types/{asset_type_id}", response_model=AssetTypeResponse)
async def get_asset_type(asset_type_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific asset type."""
    result = await db.execute(
        select(AssetType).where(AssetType.id == asset_type_id)
    )
    asset_type = result.scalar_one_or_none()

    if not asset_type:
        raise HTTPException(status_code=404, detail="Asset type not found")

    return asset_type


@router.post("/asset-types", response_model=AssetTypeResponse)
async def create_asset_type(
    asset_type_data: AssetTypeCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new asset type."""
    # Check if name already exists
    result = await db.execute(
        select(AssetType).where(AssetType.name == asset_type_data.name)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Asset type with this name already exists")

    asset_type = AssetType(**asset_type_data.model_dump())
    db.add(asset_type)
    await db.commit()
    await db.refresh(asset_type)

    return asset_type


@router.delete("/asset-types/{asset_type_id}")
async def delete_asset_type(asset_type_id: UUID, db: AsyncSession = Depends(get_db)):
    """Delete an asset type."""
    result = await db.execute(
        select(AssetType).where(AssetType.id == asset_type_id)
    )
    asset_type = result.scalar_one_or_none()

    if not asset_type:
        raise HTTPException(status_code=404, detail="Asset type not found")

    await db.delete(asset_type)
    await db.commit()

    return {"message": "Asset type deleted successfully"}
