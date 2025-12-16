from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, ForeignKey, Text, ARRAY, Enum, Table
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry
from datetime import datetime
import uuid
import enum

from app.database import Base


# =============================================================================
# ENUMS
# =============================================================================

class MeasureType(enum.Enum):
    DPI = "DPI"                    # Dispositivi di Protezione Individuale
    PROCEDURA = "PROCEDURA"        # Procedure operative
    FORMAZIONE = "FORMAZIONE"      # Formazione e addestramento
    TECNICA = "TECNICA"            # Misure tecniche/ingegneristiche
    ORGANIZZATIVA = "ORGANIZZATIVA"  # Misure organizzative


# =============================================================================
# ASSOCIATION TABLES (Many-to-Many)
# =============================================================================

# AssetType <-> RiskLibrary (un tipo di asset può avere più rischi)
asset_type_risks = Table(
    'asset_type_risks',
    Base.metadata,
    Column('asset_type_id', UUID(as_uuid=True), ForeignKey('asset_types.id', ondelete='CASCADE'), primary_key=True),
    Column('risk_id', UUID(as_uuid=True), ForeignKey('risk_library.id', ondelete='CASCADE'), primary_key=True),
    Column('severity_override', Integer, nullable=True),  # Override default severity for this asset type
    Column('probability_override', Integer, nullable=True),  # Override default probability
    Column('notes', Text, nullable=True)  # Notes specific to this association
)

# RiskLibrary <-> PreventionMeasure (un rischio può avere più misure)
risk_prevention_measures = Table(
    'risk_prevention_measures',
    Base.metadata,
    Column('risk_id', UUID(as_uuid=True), ForeignKey('risk_library.id', ondelete='CASCADE'), primary_key=True),
    Column('measure_id', UUID(as_uuid=True), ForeignKey('prevention_measures.id', ondelete='CASCADE'), primary_key=True),
    Column('priority', Integer, default=1),  # Priority order 1=highest
    Column('mandatory_for_risk', Boolean, default=False)  # Is this measure mandatory for this specific risk?
)


class Canvas(Base):
    __tablename__ = "canvases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    image_path = Column(String(500), nullable=False)

    # Calibration data
    scale_px_per_meter = Column(Float)
    calibration_point_1_x = Column(Float)
    calibration_point_1_y = Column(Float)
    calibration_point_2_x = Column(Float)
    calibration_point_2_y = Column(Float)
    calibration_distance_meters = Column(Float)

    # Image dimensions
    image_width = Column(Integer)
    image_height = Column(Integer)

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    assets = relationship("SmartAsset", back_populates="canvas", cascade="all, delete-orphan")
    interference_logs = relationship("InterferenceLog", back_populates="canvas", cascade="all, delete-orphan")


class RiskLibrary(Base):
    """
    Catalogo centralizzato dei rischi con riferimenti normativi.
    Ogni rischio può essere associato a più tipi di asset.
    """
    __tablename__ = "risk_library"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(50), nullable=False, unique=True)  # es. "R-NOISE", "R-MECH", "R-ELEC"
    title = Column(String(255), nullable=False)  # es. "Rischio Rumore"
    category = Column(String(100), nullable=False)  # es. "noise", "mechanical", "electrical"

    # Testi per il DVR
    legal_description = Column(Text, nullable=False)  # Descrizione tecnico-legale per il DVR
    legal_reference = Column(String(255))  # es. "D.Lgs 81/08 Titolo VIII Capo II"
    evaluation_criteria = Column(Text)  # Criteri di valutazione del rischio

    # Valori default (possono essere sovrascritti per AssetType specifici)
    default_severity = Column(Integer, default=2)  # 1=trascurabile, 2=lieve, 3=grave, 4=gravissimo
    default_probability = Column(Integer, default=2)  # 1=improbabile, 2=poco probabile, 3=probabile, 4=molto probabile

    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    asset_types = relationship("AssetType", secondary=asset_type_risks, back_populates="risks")
    prevention_measures = relationship("PreventionMeasure", secondary=risk_prevention_measures, back_populates="risks")

    def get_risk_level(self, severity: int = None, probability: int = None) -> str:
        """Calcola il livello di rischio R = P x D"""
        s = severity or self.default_severity
        p = probability or self.default_probability
        r = s * p
        if r >= 12:
            return "critical"
        elif r >= 8:
            return "high"
        elif r >= 4:
            return "medium"
        return "low"


class PreventionMeasure(Base):
    """
    Catalogo delle misure di prevenzione e protezione.
    Ogni misura può essere associata a più rischi.
    """
    __tablename__ = "prevention_measures"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(50), nullable=False, unique=True)  # es. "M-DPI-001", "M-PROC-002"
    description = Column(Text, nullable=False)  # es. "Utilizzo otoprotettori SNR > 25dB"
    measure_type = Column(Enum(MeasureType), nullable=False)  # DPI, PROCEDURA, FORMAZIONE, TECNICA

    # Dettagli
    implementation_details = Column(Text)  # Come implementare la misura
    verification_method = Column(Text)  # Come verificare l'attuazione
    frequency = Column(String(100))  # es. "Giornaliera", "Settimanale", "Annuale"

    # Flags
    mandatory = Column(Boolean, default=False)  # Obbligatoria per legge
    requires_training = Column(Boolean, default=False)  # Richiede formazione specifica
    requires_documentation = Column(Boolean, default=False)  # Richiede documentazione

    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    risks = relationship("RiskLibrary", secondary=risk_prevention_measures, back_populates="prevention_measures")


class AssetType(Base):
    __tablename__ = "asset_types"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False, unique=True)
    icon_name = Column(String(100), nullable=False)
    color = Column(String(7), default="#3B82F6")
    default_influence_radius_meters = Column(Float, default=0)
    risk_categories = Column(ARRAY(Text))  # Legacy field - kept for backward compatibility
    dvr_template_fields = Column(JSONB)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    assets = relationship("SmartAsset", back_populates="asset_type")
    risks = relationship("RiskLibrary", secondary=asset_type_risks, back_populates="asset_types")

    def get_dvr_data(self) -> dict:
        """
        Restituisce tutti i dati strutturati per il DVR.
        Include rischi, riferimenti normativi e misure di prevenzione.
        """
        dvr_data = {
            "asset_type": {
                "id": str(self.id),
                "name": self.name,
                "influence_radius_meters": self.default_influence_radius_meters,
            },
            "risks": [],
            "all_measures": [],
            "legal_references": set(),
        }

        for risk in self.risks:
            risk_data = {
                "code": risk.code,
                "title": risk.title,
                "category": risk.category,
                "legal_description": risk.legal_description,
                "legal_reference": risk.legal_reference,
                "severity": risk.default_severity,
                "probability": risk.default_probability,
                "risk_level": risk.get_risk_level(),
                "evaluation_criteria": risk.evaluation_criteria,
                "measures": []
            }

            if risk.legal_reference:
                dvr_data["legal_references"].add(risk.legal_reference)

            for measure in risk.prevention_measures:
                measure_data = {
                    "code": measure.code,
                    "description": measure.description,
                    "type": measure.measure_type.value,
                    "mandatory": measure.mandatory,
                    "implementation_details": measure.implementation_details,
                    "verification_method": measure.verification_method,
                    "frequency": measure.frequency,
                    "requires_training": measure.requires_training,
                }
                risk_data["measures"].append(measure_data)

                # Add to all_measures if not already present
                if measure_data not in dvr_data["all_measures"]:
                    dvr_data["all_measures"].append(measure_data)

            dvr_data["risks"].append(risk_data)

        # Convert set to list for JSON serialization
        dvr_data["legal_references"] = list(dvr_data["legal_references"])

        return dvr_data


class SmartAsset(Base):
    __tablename__ = "smart_assets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canvas_id = Column(UUID(as_uuid=True), ForeignKey("canvases.id", ondelete="CASCADE"), nullable=False)
    asset_type_id = Column(UUID(as_uuid=True), ForeignKey("asset_types.id"), nullable=False)

    # Position as PostGIS geometry
    position = Column(Geometry("POINT", srid=0))

    # Raw coordinates
    pos_x = Column(Float, nullable=False)
    pos_y = Column(Float, nullable=False)

    # Custom settings
    custom_influence_radius_meters = Column(Float)
    asset_metadata = Column(JSONB, default={})
    documents = Column(JSONB, default=[])
    is_active = Column(Boolean, default=True)

    # Custom name for this specific asset instance
    custom_name = Column(String(255), nullable=True)

    # Per-instance risk configuration
    # Format: {"R-NOISE": {"is_active": true, "severity_override": 3, "probability_override": 2, "notes": "..."}}
    active_risks = Column(JSONB, default={})

    # Custom risks added manually (not from template)
    # Format: [{"title": "Custom Risk", "description": "...", "severity": 2, "probability": 2, "measures": ["..."]}]
    custom_risks = Column(JSONB, default=[])

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    canvas = relationship("Canvas", back_populates="assets")
    asset_type = relationship("AssetType", back_populates="assets")


class InterferenceLog(Base):
    __tablename__ = "interference_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canvas_id = Column(UUID(as_uuid=True), ForeignKey("canvases.id", ondelete="CASCADE"), nullable=False)
    source_asset_id = Column(UUID(as_uuid=True), ForeignKey("smart_assets.id", ondelete="CASCADE"), nullable=False)
    affected_asset_id = Column(UUID(as_uuid=True), ForeignKey("smart_assets.id", ondelete="CASCADE"), nullable=False)

    risk_type = Column(String(100), nullable=False)
    risk_level = Column(String(20), default="medium")
    distance_meters = Column(Float)

    include_in_dvr = Column(Boolean, default=True)
    dvr_description = Column(Text)

    detected_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    resolved_at = Column(DateTime(timezone=True))

    # Relationships
    canvas = relationship("Canvas", back_populates="interference_logs")
    source_asset = relationship("SmartAsset", foreign_keys=[source_asset_id])
    affected_asset = relationship("SmartAsset", foreign_keys=[affected_asset_id])
