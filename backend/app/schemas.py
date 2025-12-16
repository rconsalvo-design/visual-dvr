from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime
from uuid import UUID


# ============ Asset Type Schemas ============
class AssetTypeBase(BaseModel):
    name: str
    icon_name: str
    color: str = "#3B82F6"
    default_influence_radius_meters: float = 0
    risk_categories: Optional[List[str]] = None


class AssetTypeCreate(AssetTypeBase):
    pass


class AssetTypeResponse(AssetTypeBase):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Smart Asset Schemas ============
class SmartAssetBase(BaseModel):
    asset_type_id: UUID
    pos_x: float
    pos_y: float
    custom_influence_radius_meters: Optional[float] = None
    asset_metadata: Optional[dict] = Field(default={})
    is_active: bool = True


class SmartAssetCreate(SmartAssetBase):
    canvas_id: UUID


class SmartAssetUpdate(BaseModel):
    pos_x: Optional[float] = None
    pos_y: Optional[float] = None
    custom_influence_radius_meters: Optional[float] = None
    asset_metadata: Optional[dict] = None
    is_active: Optional[bool] = None
    custom_name: Optional[str] = None


class SmartAssetResponse(BaseModel):
    id: UUID
    canvas_id: UUID
    asset_type_id: UUID
    pos_x: float
    pos_y: float
    custom_influence_radius_meters: Optional[float] = None
    asset_metadata: Optional[dict] = Field(default={})
    is_active: bool = True
    custom_name: Optional[str] = None
    active_risks: Optional[dict] = Field(default={})
    custom_risks: Optional[List[dict]] = Field(default=[])
    created_at: datetime
    updated_at: datetime
    asset_type: Optional[AssetTypeResponse] = None

    class Config:
        from_attributes = True


# ============ Canvas Schemas ============
class CanvasBase(BaseModel):
    name: str
    description: Optional[str] = None


class CanvasCreate(CanvasBase):
    pass


class CalibrationData(BaseModel):
    point_1_x: float
    point_1_y: float
    point_2_x: float
    point_2_y: float
    distance_meters: float


class CanvasUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class CanvasResponse(CanvasBase):
    id: UUID
    image_path: str
    scale_px_per_meter: Optional[float] = None
    calibration_point_1_x: Optional[float] = None
    calibration_point_1_y: Optional[float] = None
    calibration_point_2_x: Optional[float] = None
    calibration_point_2_y: Optional[float] = None
    calibration_distance_meters: Optional[float] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    assets: Optional[List[SmartAssetResponse]] = []

    class Config:
        from_attributes = True


# ============ Interference Schemas ============
class InterferenceBase(BaseModel):
    source_asset_id: UUID
    affected_asset_id: UUID
    risk_type: str
    risk_level: str = "medium"
    distance_meters: Optional[float] = None
    dvr_description: Optional[str] = None


class InterferenceResponse(InterferenceBase):
    id: UUID
    canvas_id: UUID
    include_in_dvr: bool
    detected_at: datetime
    resolved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============ Proximity Check Response ============
class ProximityAlert(BaseModel):
    source_asset_id: UUID
    source_asset_name: str
    affected_asset_id: UUID
    affected_asset_name: str
    risk_type: str
    risk_level: str
    distance_meters: float
    distance_pixels: float
    message: str


class ProximityCheckResponse(BaseModel):
    alerts: List[ProximityAlert]
    total_alerts: int


# ============ Risk Management Schemas ============
class PreventionMeasureResponse(BaseModel):
    """Prevention measure details for frontend display."""
    code: str
    description: str
    measure_type: str
    mandatory: bool
    implementation_details: Optional[str] = None
    frequency: Optional[str] = None


class RiskResponse(BaseModel):
    """Risk details from the Knowledge Graph."""
    code: str
    title: str
    category: str
    legal_description: Optional[str] = None
    legal_reference: Optional[str] = None
    default_severity: int
    default_probability: int
    risk_level: str  # calculated: low/medium/high/critical
    measures: List[PreventionMeasureResponse] = []


class AssetRiskConfig(BaseModel):
    """Per-asset risk configuration."""
    is_active: bool = True
    severity_override: Optional[int] = None
    probability_override: Optional[int] = None
    notes: Optional[str] = None


class AssetRiskItem(BaseModel):
    """A risk item with its configuration for a specific asset."""
    code: str
    title: str
    category: str
    is_active: bool  # Whether this risk is enabled for this asset instance
    severity: int  # Effective severity (override or default)
    probability: int  # Effective probability (override or default)
    risk_level: str  # Calculated level based on effective values
    legal_reference: Optional[str] = None
    measures: List[PreventionMeasureResponse] = []
    notes: Optional[str] = None


class CustomRisk(BaseModel):
    """Custom risk added manually by user."""
    id: Optional[str] = None  # UUID generated on backend if not provided
    title: str
    description: str
    severity: int = Field(ge=1, le=4)
    probability: int = Field(ge=1, le=4)
    measures: List[str] = []  # Free-text measure descriptions


class AssetFullDetailsResponse(BaseModel):
    """Complete asset details including all risks and measures."""
    # Basic asset info
    id: UUID
    canvas_id: UUID
    asset_type_id: UUID
    pos_x: float
    pos_y: float
    custom_influence_radius_meters: Optional[float] = None
    asset_metadata: Optional[dict] = Field(default={})
    is_active: bool = True
    created_at: datetime
    updated_at: datetime

    # Asset type info
    asset_type: Optional[AssetTypeResponse] = None

    # Custom name for display
    custom_name: Optional[str] = None
    display_name: str  # asset_type.name or custom_name

    # Risks from template (Knowledge Graph)
    template_risks: List[AssetRiskItem] = []

    # Custom risks added by user
    custom_risks: List[CustomRisk] = []

    # Summary stats
    total_risks: int
    active_risks_count: int
    critical_risks_count: int
    high_risks_count: int

    class Config:
        from_attributes = True


class AssetRisksUpdateRequest(BaseModel):
    """Request to update asset risk configuration."""
    # Map of risk_code -> config
    active_risks: dict[str, AssetRiskConfig] = {}
    # Custom risks list
    custom_risks: List[CustomRisk] = []
    # Optional custom name
    custom_name: Optional[str] = None
    # Optional custom radius
    custom_influence_radius_meters: Optional[float] = None
