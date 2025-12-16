"""
Document Generator Service
Generates DVR documents in PDF and DOCX formats.

Architecture:
1. Data Gathering: Fetch assets and canvas from DB
2. Data Processing: Calculate stats, composite floor plan image (Pillow)
3. Rendering Strategy: PDF (WeasyPrint) or DOCX (docxtpl)
"""

import io
import base64
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from collections import Counter

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML, CSS
from docxtpl import DocxTemplate, InlineImage, RichText
from docx.shared import Mm
from PIL import Image

from app.models import Canvas, SmartAsset, AssetType, RiskLibrary, PreventionMeasure, asset_type_risks, risk_prevention_measures
from app.services.image_compositor import image_compositor


class DocumentGenerator:
    """
    Generates DVR (Documento Valutazione Rischi) in PDF and DOCX formats.

    Usage:
        generator = DocumentGenerator(canvas_id, db_session)
        pdf_bytes = await generator.generate_pdf()
        docx_bytes = await generator.generate_docx()
    """

    # Paths
    TEMPLATES_DIR = Path(__file__).parent.parent / "templates" / "dvr"
    DOCX_TEMPLATE = TEMPLATES_DIR / "template_dvr_base.docx"
    HTML_TEMPLATE = "base.html"
    UPLOADS_DIR = Path("/app/uploads")

    def __init__(self, canvas_id: str, db: AsyncSession):
        self.canvas_id = canvas_id
        self.db = db
        self._canvas: Optional[Canvas] = None
        self._assets: List[SmartAsset] = []
        self._alerts: List[Dict] = []
        self._context: Optional[Dict[str, Any]] = None
        self._composite_image: Optional[Image.Image] = None

    # =========================================================================
    # PHASE 1: DATA GATHERING
    # =========================================================================

    async def _fetch_canvas(self) -> Canvas:
        """Fetch canvas with all assets and their types."""
        result = await self.db.execute(
            select(Canvas)
            .where(Canvas.id == self.canvas_id)
            .options(
                selectinload(Canvas.assets).selectinload(SmartAsset.asset_type)
            )
        )
        canvas = result.scalar_one_or_none()
        if not canvas:
            raise ValueError(f"Canvas not found: {self.canvas_id}")
        return canvas

    async def _fetch_risk_library(self) -> Dict[str, Dict]:
        """
        Fetch all risks with their prevention measures from the Knowledge Graph.
        Returns a dict keyed by risk code for quick lookup.
        """
        result = await self.db.execute(
            select(RiskLibrary)
            .options(selectinload(RiskLibrary.prevention_measures))
            .where(RiskLibrary.is_active == True)
        )
        risks = result.scalars().all()

        risk_map = {}
        for risk in risks:
            measures = []
            for m in risk.prevention_measures:
                measures.append({
                    "code": m.code,
                    "description": m.description,
                    "type": m.measure_type.value if m.measure_type else "N/A",
                    "mandatory": m.mandatory,
                    "implementation_details": m.implementation_details,
                    "verification_method": m.verification_method,
                    "frequency": m.frequency,
                    "requires_training": m.requires_training,
                })

            risk_map[risk.code] = {
                "code": risk.code,
                "title": risk.title,
                "category": risk.category,
                "legal_description": risk.legal_description,
                "legal_reference": risk.legal_reference,
                "evaluation_criteria": risk.evaluation_criteria,
                "default_severity": risk.default_severity,
                "default_probability": risk.default_probability,
                "risk_level": risk.get_risk_level(),
                "measures": measures,
            }

        return risk_map

    async def _fetch_asset_type_risks(self) -> Dict[str, List[str]]:
        """
        Fetch the mapping of asset type names to their associated risk codes.
        """
        result = await self.db.execute(
            select(AssetType)
            .options(selectinload(AssetType.risks))
        )
        asset_types = result.scalars().all()

        mapping = {}
        for at in asset_types:
            mapping[at.name] = [r.code for r in at.risks]

        return mapping

    async def _fetch_alerts(self) -> List[Dict]:
        """Fetch proximity alerts using PostGIS spatial query."""
        if not self._canvas or not self._canvas.scale_px_per_meter:
            return []

        scale = self._canvas.scale_px_per_meter

        query = text("""
            WITH asset_data AS (
                SELECT
                    sa.id,
                    sa.pos_x,
                    sa.pos_y,
                    sa.position,
                    at.name as asset_name,
                    at.id as asset_type_id,
                    at.risk_categories,
                    COALESCE(sa.custom_influence_radius_meters, at.default_influence_radius_meters) as influence_radius
                FROM smart_assets sa
                JOIN asset_types at ON sa.asset_type_id = at.id
                WHERE sa.canvas_id = :canvas_id AND sa.is_active = true
            )
            SELECT
                source.id as source_id,
                source.asset_name as source_name,
                source.asset_type_id as source_type_id,
                source.pos_x as source_x,
                source.pos_y as source_y,
                source.risk_categories as source_risks,
                source.influence_radius as source_radius,
                target.id as target_id,
                target.asset_name as target_name,
                target.pos_x as target_x,
                target.pos_y as target_y,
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

        result = await self.db.execute(query, {"canvas_id": self.canvas_id, "scale": scale})
        rows = result.fetchall()

        alerts = []
        for row in rows:
            risk_categories = row.source_risks or []
            risk_type = risk_categories[0] if risk_categories else "proximity"

            # Calculate risk level based on distance ratio
            distance_ratio = row.distance_meters / row.source_radius if row.source_radius > 0 else 1
            if distance_ratio < 0.3:
                risk_level = "critical"
            elif distance_ratio < 0.6:
                risk_level = "high"
            elif distance_ratio < 0.8:
                risk_level = "medium"
            else:
                risk_level = "low"

            alerts.append({
                "source_asset_id": str(row.source_id),
                "source_asset_name": row.source_name,
                "source_x": row.source_x,
                "source_y": row.source_y,
                "affected_asset_id": str(row.target_id),
                "affected_asset_name": row.target_name,
                "target_x": row.target_x,
                "target_y": row.target_y,
                "risk_type": risk_type,
                "risk_level": risk_level,
                "distance_meters": round(row.distance_meters, 2),
                "message": f"{row.target_name} is within {row.source_radius}m influence zone of {row.source_name}"
            })

        return alerts

    # =========================================================================
    # PHASE 2: DATA PROCESSING (Common for PDF and DOCX)
    # =========================================================================

    def _get_asset_alert_level(self, asset_id: str) -> Optional[str]:
        """Get the highest alert level for an asset."""
        levels = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        max_level = None
        max_score = 0

        for alert in self._alerts:
            if alert["source_asset_id"] == asset_id or alert["affected_asset_id"] == asset_id:
                score = levels.get(alert["risk_level"], 0)
                if score > max_score:
                    max_score = score
                    max_level = alert["risk_level"]

        return max_level

    def _build_asset_types_summary(self) -> List[Dict]:
        """Build summary of assets grouped by type."""
        type_counts = Counter()
        type_info = {}

        for asset in self._assets:
            at = asset.asset_type
            if at:
                type_counts[at.id] += 1
                if at.id not in type_info:
                    type_info[at.id] = {
                        "name": at.name,
                        "influence_radius": at.default_influence_radius_meters,
                        "risk_categories": at.risk_categories or [],
                        "color": at.color
                    }

        summary = []
        for type_id, count in type_counts.items():
            info = type_info[type_id]
            summary.append({
                "name": info["name"],
                "count": count,
                "influence_radius": info["influence_radius"],
                "risk_categories": info["risk_categories"],
                "color": info["color"]
            })

        return sorted(summary, key=lambda x: x["count"], reverse=True)

    def _generate_composite_image(self) -> Image.Image:
        """Generate floor plan image with assets overlaid using Pillow."""
        # Build asset data for compositor
        assets_data = []
        for asset in self._assets:
            assets_data.append({
                "pos_x": asset.pos_x,
                "pos_y": asset.pos_y,
                "custom_influence_radius_meters": asset.custom_influence_radius_meters,
                "alert_level": self._get_asset_alert_level(str(asset.id)),
                "asset_type": {
                    "name": asset.asset_type.name if asset.asset_type else "Unknown",
                    "icon_name": asset.asset_type.icon_name if asset.asset_type else "user",
                    "color": asset.asset_type.color if asset.asset_type else "#3B82F6",
                    "default_influence_radius_meters": asset.asset_type.default_influence_radius_meters if asset.asset_type else 0
                }
            })

        # Build interference data
        interferences = [
            {
                "source_x": alert["source_x"],
                "source_y": alert["source_y"],
                "target_x": alert["target_x"],
                "target_y": alert["target_y"],
                "risk_level": alert["risk_level"]
            }
            for alert in self._alerts
        ]

        # Generate composite
        return image_compositor.composite_floor_plan(
            image_path=self._canvas.image_path,
            assets=assets_data,
            interferences=interferences,
            scale_px_per_meter=self._canvas.scale_px_per_meter,
            show_influence_radius=True,
            show_labels=True,
            show_interference_lines=True
        )

    async def _fetch_assets_with_risks(self) -> List[SmartAsset]:
        """
        Fetch all assets with their asset_type and associated risks/measures.
        This is needed for per-instance risk configuration.
        """
        result = await self.db.execute(
            select(SmartAsset)
            .where(SmartAsset.canvas_id == self.canvas_id)
            .options(
                selectinload(SmartAsset.asset_type)
                .selectinload(AssetType.risks)
                .selectinload(RiskLibrary.prevention_measures)
            )
        )
        return list(result.scalars().all())

    def _build_assets_details(self, assets: List[SmartAsset]) -> List[Dict]:
        """
        Build detailed asset information including ACTIVE risks only.
        Respects user toggles from the Asset Inspector sidebar.
        """
        assets_details = []

        for asset in assets:
            # Get custom name or asset type name
            display_name = asset.custom_name or (asset.asset_type.name if asset.asset_type else "Unknown Asset")

            # Get per-instance risk configuration
            active_risks_config = asset.active_risks or {}

            # Build list of ACTIVE risks only
            active_risks = []
            if asset.asset_type and asset.asset_type.risks:
                for risk in asset.asset_type.risks:
                    risk_code = risk.code

                    # Check if user has disabled this risk
                    risk_config = active_risks_config.get(risk_code, {})
                    is_active = risk_config.get("is_active", True)  # Default: active

                    if not is_active:
                        continue  # Skip disabled risks

                    # Get effective severity/probability (use override if set)
                    severity = risk_config.get("severity_override") or risk.default_severity
                    probability = risk_config.get("probability_override") or risk.default_probability

                    # Calculate risk level
                    r = severity * probability
                    if r >= 12:
                        risk_level = "CRITICAL"
                    elif r >= 8:
                        risk_level = "HIGH"
                    elif r >= 4:
                        risk_level = "MEDIUM"
                    else:
                        risk_level = "LOW"

                    # Build measures list (descriptions only for template)
                    measures = []
                    measure_details = []
                    for m in risk.prevention_measures:
                        measures.append(m.description)
                        measure_details.append({
                            "code": m.code,
                            "description": m.description,
                            "type": m.measure_type.value if m.measure_type else "N/A",
                            "mandatory": m.mandatory,
                            "implementation_details": m.implementation_details,
                            "frequency": m.frequency,
                        })

                    active_risks.append({
                        "code": risk_code,
                        "title": risk.title,
                        "category": risk.category,
                        "legal_description": risk.legal_description or "",
                        "legal_reference": risk.legal_reference,
                        "severity": severity,
                        "probability": probability,
                        "risk_level": risk_level,
                        "measures": measures,  # List of descriptions (for simple join)
                        "measure_details": measure_details,  # Full measure objects
                        "notes": risk_config.get("notes"),
                    })

            # Add custom risks (always active)
            custom_risks = asset.custom_risks or []
            for cr in custom_risks:
                severity = cr.get("severity", 2)
                probability = cr.get("probability", 2)
                r = severity * probability
                if r >= 12:
                    risk_level = "CRITICAL"
                elif r >= 8:
                    risk_level = "HIGH"
                elif r >= 4:
                    risk_level = "MEDIUM"
                else:
                    risk_level = "LOW"

                active_risks.append({
                    "code": f"CUSTOM-{cr.get('id', 'N/A')[:8]}",
                    "title": cr.get("title", "Rischio Personalizzato"),
                    "category": "custom",
                    "legal_description": cr.get("description", ""),
                    "legal_reference": None,
                    "severity": severity,
                    "probability": probability,
                    "risk_level": risk_level,
                    "measures": cr.get("measures", []),
                    "measure_details": [{"description": m, "type": "CUSTOM", "mandatory": False} for m in cr.get("measures", [])],
                    "notes": None,
                })

            # Include asset even if no active risks (still useful for inventory)
            assets_details.append({
                "id": str(asset.id),
                "name": display_name,
                "pos_x": round(asset.pos_x, 1),
                "pos_y": round(asset.pos_y, 1),
                "asset_type_name": asset.asset_type.name if asset.asset_type else "Unknown",
                "influence_radius": asset.custom_influence_radius_meters or (asset.asset_type.default_influence_radius_meters if asset.asset_type else 0),
                "active_risks": active_risks,
                "active_risks_count": len(active_risks),
                "has_critical": any(r["risk_level"] == "CRITICAL" for r in active_risks),
                "has_high": any(r["risk_level"] == "HIGH" for r in active_risks),
            })

        return assets_details

    def _build_detailed_risk_assessments(
        self,
        risk_library: Dict[str, Dict],
        asset_type_risks_map: Dict[str, List[str]]
    ) -> List[Dict]:
        """
        Build detailed risk assessments for each asset type present in the canvas.
        Each assessment includes full legal description and prevention measures.
        """
        # Get unique asset types from canvas
        asset_types_in_canvas = set()
        for asset in self._assets:
            if asset.asset_type:
                asset_types_in_canvas.add(asset.asset_type.name)

        assessments = []
        all_legal_references = set()
        all_measures = {}  # Deduplicated by code

        for asset_type_name in sorted(asset_types_in_canvas):
            risk_codes = asset_type_risks_map.get(asset_type_name, [])

            for risk_code in risk_codes:
                risk_data = risk_library.get(risk_code)
                if not risk_data:
                    continue

                # Count how many assets of this type
                asset_count = sum(1 for a in self._assets if a.asset_type and a.asset_type.name == asset_type_name)

                assessment = {
                    "asset_type_name": asset_type_name,
                    "asset_count": asset_count,
                    "risk_code": risk_data["code"],
                    "risk_title": risk_data["title"],
                    "risk_category": risk_data["category"],
                    "legal_description": risk_data["legal_description"],
                    "legal_reference": risk_data["legal_reference"],
                    "evaluation_criteria": risk_data["evaluation_criteria"],
                    "severity": risk_data["default_severity"],
                    "probability": risk_data["default_probability"],
                    "risk_level": risk_data["risk_level"],
                    "measures": risk_data["measures"],
                }
                assessments.append(assessment)

                # Collect legal references
                if risk_data["legal_reference"]:
                    all_legal_references.add(risk_data["legal_reference"])

                # Collect measures (deduplicated)
                for m in risk_data["measures"]:
                    if m["code"] not in all_measures:
                        all_measures[m["code"]] = m

        return {
            "assessments": assessments,
            "legal_references": sorted(list(all_legal_references)),
            "all_measures": sorted(all_measures.values(), key=lambda x: x["code"]),
        }

    async def _prepare_context(self) -> Dict[str, Any]:
        """
        Prepare the common context dictionary for both PDF and DOCX.
        All calculations done here - templates just display values.
        """
        # Phase 1: Data Gathering
        self._canvas = await self._fetch_canvas()
        self._assets = list(self._canvas.assets)
        self._alerts = await self._fetch_alerts()

        # Fetch Knowledge Graph data
        risk_library = await self._fetch_risk_library()
        asset_type_risks_map = await self._fetch_asset_type_risks()

        # Fetch assets with full risk relationships for per-instance config
        assets_with_risks = await self._fetch_assets_with_risks()

        # Build assets_details with ACTIVE risks only (respects user toggles)
        assets_details = self._build_assets_details(assets_with_risks)

        # Phase 2: Data Processing
        self._composite_image = self._generate_composite_image()

        # Build assets list with alert levels
        assets_with_alerts = []
        for asset in self._assets:
            assets_with_alerts.append({
                "id": str(asset.id),
                "pos_x": asset.pos_x,
                "pos_y": asset.pos_y,
                "custom_influence_radius_meters": asset.custom_influence_radius_meters,
                "alert_level": self._get_asset_alert_level(str(asset.id)),
                "asset_type": {
                    "name": asset.asset_type.name if asset.asset_type else "Unknown",
                    "icon_name": asset.asset_type.icon_name if asset.asset_type else "user",
                    "color": asset.asset_type.color if asset.asset_type else "#3B82F6",
                    "default_influence_radius_meters": asset.asset_type.default_influence_radius_meters if asset.asset_type else 0
                }
            })

        # Calculate stats
        total_alerts = len(self._alerts)
        critical_alerts = len([a for a in self._alerts if a["risk_level"] == "critical"])
        high_alerts = len([a for a in self._alerts if a["risk_level"] == "high"])

        # Build detailed risk assessments from Knowledge Graph
        risk_assessment_data = self._build_detailed_risk_assessments(risk_library, asset_type_risks_map)

        # Enrich alerts with risk library data
        enriched_alerts = []
        for alert in self._alerts:
            enriched_alert = {**alert}
            # Find risk codes for source asset type
            source_risk_codes = asset_type_risks_map.get(alert["source_asset_name"], [])
            if source_risk_codes:
                # Get first matching risk for detailed info
                primary_risk = risk_library.get(source_risk_codes[0])
                if primary_risk:
                    enriched_alert["risk_title"] = primary_risk["title"]
                    enriched_alert["legal_description"] = primary_risk["legal_description"]
                    enriched_alert["legal_reference"] = primary_risk["legal_reference"]
                    enriched_alert["measures"] = primary_risk["measures"]
                else:
                    enriched_alert["risk_title"] = alert["risk_type"]
                    enriched_alert["legal_description"] = None
                    enriched_alert["legal_reference"] = None
                    enriched_alert["measures"] = []
            else:
                enriched_alert["risk_title"] = alert["risk_type"]
                enriched_alert["legal_description"] = None
                enriched_alert["legal_reference"] = None
                enriched_alert["measures"] = []

            # Get all associated risks for this asset type
            enriched_alert["all_risk_codes"] = source_risk_codes
            enriched_alert["all_risks"] = [risk_library.get(rc) for rc in source_risk_codes if risk_library.get(rc)]

            enriched_alerts.append(enriched_alert)

        # Build context
        self._context = {
            # Canvas info
            "canvas": {
                "id": str(self._canvas.id),
                "name": self._canvas.name,
                "description": self._canvas.description,
                "image_width": self._canvas.image_width,
                "image_height": self._canvas.image_height,
                "scale_px_per_meter": self._canvas.scale_px_per_meter or 0,
            },

            # Statistics (pre-calculated!)
            "total_assets": len(self._assets),
            "total_alerts": total_alerts,
            "critical_alerts": critical_alerts,
            "high_alerts": high_alerts,

            # Data lists
            "assets": assets_with_alerts,
            "asset_types_summary": self._build_asset_types_summary(),
            "alerts": enriched_alerts,

            # NEW: Per-asset risk details (respects user toggles from Inspector)
            "assets_details": assets_details,

            # Knowledge Graph Data - Detailed Risk Assessments
            "risk_assessments": risk_assessment_data["assessments"],
            "legal_references": risk_assessment_data["legal_references"],
            "all_measures": risk_assessment_data["all_measures"],

            # Metadata
            "generation_date": datetime.now().strftime("%d/%m/%Y %H:%M"),

            # Image stream (raw - will be converted per format)
            "_raw_image": self._composite_image
        }

        return self._context

    # =========================================================================
    # PHASE 3: RENDERING STRATEGIES
    # =========================================================================

    async def generate_pdf(self) -> bytes:
        """
        Generate DVR as PDF using WeasyPrint.
        Image is embedded as base64 in HTML.
        """
        if not self._context:
            await self._prepare_context()

        # Convert image to base64 for HTML embedding
        img_buffer = io.BytesIO()
        self._context["_raw_image"].save(img_buffer, format="PNG")
        img_buffer.seek(0)
        floor_plan_base64 = base64.b64encode(img_buffer.read()).decode("utf-8")

        # Add base64 image to context
        context = {**self._context, "floor_plan_base64": floor_plan_base64}
        del context["_raw_image"]  # Remove raw image from template context

        # Load and render Jinja2 template
        env = Environment(loader=FileSystemLoader(str(self.TEMPLATES_DIR)))
        template = env.get_template(self.HTML_TEMPLATE)
        html_content = template.render(**context)

        # Generate PDF with WeasyPrint
        pdf_buffer = io.BytesIO()
        HTML(string=html_content).write_pdf(pdf_buffer)
        pdf_buffer.seek(0)

        return pdf_buffer.read()

    async def generate_docx(self) -> bytes:
        """
        Generate DVR as DOCX using docxtpl.
        Image is inserted as InlineImage object.
        """
        if not self._context:
            await self._prepare_context()

        # Check template exists
        if not self.DOCX_TEMPLATE.exists():
            raise FileNotFoundError(
                f"DOCX template not found: {self.DOCX_TEMPLATE}. "
                "Please create it manually in Microsoft Word with Jinja2 tags."
            )

        # Load template
        doc = DocxTemplate(str(self.DOCX_TEMPLATE))

        # Convert PIL Image to stream for InlineImage
        img_buffer = io.BytesIO()
        self._context["_raw_image"].save(img_buffer, format="PNG")
        img_buffer.seek(0)

        # Build DOCX context - InlineImage for floor plan
        context = {**self._context}
        context["floor_plan_image"] = InlineImage(
            doc,
            img_buffer,
            width=Mm(160)  # A4 width with margins
        )
        del context["_raw_image"]  # Remove raw image

        # Generate RichText summaries with proper line breaks for Word
        asset_rt = RichText()
        asset_types_summary = self._context.get("asset_types_summary", [])
        if asset_types_summary:
            for i, at in enumerate(asset_types_summary):
                risks = ", ".join(at.get("risk_categories", [])) or "N/A"
                asset_rt.add(f"• {at['name']}: {at['count']} unità, raggio {at['influence_radius']}m, rischi: {risks}")
                if i < len(asset_types_summary) - 1:
                    asset_rt.add("\a")  # Line break in Word
        else:
            asset_rt.add("Nessun asset configurato")
        context["asset_types_text"] = asset_rt

        # Alerts summary (brief)
        alert_rt = RichText()
        alerts = self._context.get("alerts", [])
        if alerts:
            for i, alert in enumerate(alerts):
                alert_rt.add(f"• {alert['source_asset_name']} → {alert['affected_asset_name']}: ")
                alert_rt.add(f"{alert.get('risk_title', alert['risk_type'])}, {alert['distance_meters']}m, livello ", bold=False)
                level = alert['risk_level']
                color = {'critical': 'FF0000', 'high': 'FF6600', 'medium': 'FFAA00', 'low': '00AA00'}.get(level, '000000')
                alert_rt.add(level.upper(), bold=True, color=color)
                if i < len(alerts) - 1:
                    alert_rt.add("\a")
        else:
            alert_rt.add("Nessuna interferenza rilevata. Configurazione sicura.", color='00AA00')
        context["alerts_text"] = alert_rt

        # =====================================================================
        # PER-ASSET SPECIFIC RISKS (respects user toggles from Inspector)
        # This is the NEW section requested - shows only ACTIVE risks per asset
        # =====================================================================
        assets_details_rt = RichText()
        assets_details = self._context.get("assets_details", [])

        # Filter to only assets with active risks
        assets_with_active_risks = [a for a in assets_details if a["active_risks_count"] > 0]

        if assets_with_active_risks:
            for i, asset in enumerate(assets_with_active_risks):
                # Asset header
                if i > 0:
                    assets_details_rt.add("\a")
                    assets_details_rt.add("___________________________________________________")
                    assets_details_rt.add("\a\a")

                assets_details_rt.add(f"SCHEDA MACCHINA: {asset['name'].upper()}", bold=True, size=26)
                assets_details_rt.add("\a")
                assets_details_rt.add(f"Tipo: {asset['asset_type_name']} | Posizione: ({asset['pos_x']}, {asset['pos_y']}) | Raggio influenza: {asset['influence_radius']}m", italic=True)
                assets_details_rt.add("\a\a")

                # Summary badges
                if asset["has_critical"]:
                    assets_details_rt.add("⚠ RISCHI CRITICI PRESENTI ", bold=True, color='FF0000')
                elif asset["has_high"]:
                    assets_details_rt.add("⚠ RISCHI ALTI PRESENTI ", bold=True, color='FF6600')
                assets_details_rt.add(f"({asset['active_risks_count']} rischi attivi)")
                assets_details_rt.add("\a\a")

                # Loop through active risks
                for risk in asset["active_risks"]:
                    # Risk title with level badge
                    level = risk["risk_level"]
                    level_color = {'CRITICAL': 'FF0000', 'HIGH': 'FF6600', 'MEDIUM': 'FFAA00', 'LOW': '00AA00'}.get(level, '000000')

                    assets_details_rt.add(f"► Rischio: {risk['title']}", bold=True)
                    assets_details_rt.add(" (Livello: ")
                    assets_details_rt.add(level, bold=True, color=level_color)
                    assets_details_rt.add(f", P={risk['probability']}, D={risk['severity']})")
                    assets_details_rt.add("\a")

                    # Legal reference
                    if risk.get("legal_reference"):
                        assets_details_rt.add(f"   Rif. Normativo: {risk['legal_reference']}", italic=True)
                        assets_details_rt.add("\a")

                    # Legal description (condensed)
                    if risk.get("legal_description"):
                        desc = risk["legal_description"].replace("\n", " ").strip()
                        if len(desc) > 300:
                            desc = desc[:300] + "..."
                        assets_details_rt.add(f"   Descrizione: {desc}")
                        assets_details_rt.add("\a")

                    # Prevention measures (compact list)
                    measures = risk.get("measures", [])
                    if measures:
                        assets_details_rt.add("   Misure di Prevenzione:", bold=True)
                        assets_details_rt.add("\a")
                        # Join measures with semicolon for compact display
                        measures_text = "; ".join(measures[:5])  # Limit to first 5
                        if len(measures) > 5:
                            measures_text += f" (+{len(measures) - 5} altre)"
                        assets_details_rt.add(f"   {measures_text}")
                        assets_details_rt.add("\a")

                    assets_details_rt.add("\a")  # Space between risks
        else:
            assets_details_rt.add("Nessun rischio specifico attivo per gli asset presenti.", italic=True)
            assets_details_rt.add("\a")
            assets_details_rt.add("Nota: I rischi possono essere stati disattivati dall'utente nell'Inspector laterale.", italic=True)

        context["assets_details_text"] = assets_details_rt

        # =====================================================================
        # DETAILED RISK ASSESSMENTS (from Knowledge Graph)
        # =====================================================================
        risk_assessments_rt = RichText()
        risk_assessments = self._context.get("risk_assessments", [])

        if risk_assessments:
            current_asset_type = None
            for assessment in risk_assessments:
                # Group by asset type
                if assessment["asset_type_name"] != current_asset_type:
                    if current_asset_type is not None:
                        risk_assessments_rt.add("\a\a")  # Double line break between asset types
                    current_asset_type = assessment["asset_type_name"]
                    risk_assessments_rt.add(f"ATTREZZATURA: {current_asset_type.upper()}", bold=True, size=24)
                    risk_assessments_rt.add(f" ({assessment['asset_count']} unità presenti)")
                    risk_assessments_rt.add("\a\a")

                # Risk title and level
                level = assessment["risk_level"]
                level_color = {'critical': 'FF0000', 'high': 'FF6600', 'medium': 'FFAA00', 'low': '00AA00'}.get(level, '000000')
                risk_assessments_rt.add(f"► {assessment['risk_title']}", bold=True)
                risk_assessments_rt.add(" - Livello: ")
                risk_assessments_rt.add(level.upper(), bold=True, color=level_color)
                risk_assessments_rt.add(f" (P={assessment['probability']}, D={assessment['severity']})")
                risk_assessments_rt.add("\a")

                # Legal reference
                if assessment.get("legal_reference"):
                    risk_assessments_rt.add("Riferimento normativo: ", italic=True)
                    risk_assessments_rt.add(assessment["legal_reference"], bold=True)
                    risk_assessments_rt.add("\a")

                # Legal description
                if assessment.get("legal_description"):
                    risk_assessments_rt.add("\a")
                    risk_assessments_rt.add("Descrizione del rischio:", bold=True, underline=True)
                    risk_assessments_rt.add("\a")
                    # Clean up newlines in description
                    desc = assessment["legal_description"].replace("\n", " ").strip()
                    risk_assessments_rt.add(desc)
                    risk_assessments_rt.add("\a")

                # Evaluation criteria
                if assessment.get("evaluation_criteria"):
                    risk_assessments_rt.add("\a")
                    risk_assessments_rt.add("Criteri di valutazione: ", bold=True)
                    criteria = assessment["evaluation_criteria"].replace("\n", " ").strip()
                    risk_assessments_rt.add(criteria)
                    risk_assessments_rt.add("\a")

                # Prevention measures
                measures = assessment.get("measures", [])
                if measures:
                    risk_assessments_rt.add("\a")
                    risk_assessments_rt.add("MISURE DI PREVENZIONE E PROTEZIONE:", bold=True, underline=True)
                    risk_assessments_rt.add("\a")

                    for m in measures:
                        # Measure type badge
                        m_type = m.get("type", "N/A")
                        type_colors = {
                            'DPI': '0066CC',
                            'PROCEDURA': '009900',
                            'FORMAZIONE': 'CC6600',
                            'TECNICA': '660099',
                            'ORGANIZZATIVA': '990066'
                        }
                        risk_assessments_rt.add(f"  [{m_type}] ", bold=True, color=type_colors.get(m_type, '000000'))
                        risk_assessments_rt.add(m.get("description", ""))
                        if m.get("mandatory"):
                            risk_assessments_rt.add(" (OBBLIGATORIA)", bold=True, color='FF0000')
                        risk_assessments_rt.add("\a")

                        # Implementation details
                        if m.get("implementation_details"):
                            risk_assessments_rt.add(f"     Dettagli: {m['implementation_details']}", italic=True)
                            risk_assessments_rt.add("\a")

                        # Frequency
                        if m.get("frequency"):
                            risk_assessments_rt.add(f"     Frequenza: {m['frequency']}", italic=True)
                            risk_assessments_rt.add("\a")

                risk_assessments_rt.add("\a")  # Separator between risks
        else:
            risk_assessments_rt.add("Nessun rischio specifico associato agli asset presenti.", italic=True)

        context["risk_assessments_text"] = risk_assessments_rt

        # =====================================================================
        # LEGAL REFERENCES SUMMARY
        # =====================================================================
        legal_refs_rt = RichText()
        legal_references = self._context.get("legal_references", [])
        if legal_references:
            for i, ref in enumerate(legal_references):
                legal_refs_rt.add(f"• {ref}")
                if i < len(legal_references) - 1:
                    legal_refs_rt.add("\a")
        else:
            legal_refs_rt.add("Nessun riferimento normativo applicabile.")
        context["legal_references_text"] = legal_refs_rt

        # =====================================================================
        # ALL MEASURES SUMMARY (deduplicated)
        # =====================================================================
        all_measures_rt = RichText()
        all_measures = self._context.get("all_measures", [])
        if all_measures:
            # Group by type
            measures_by_type = {}
            for m in all_measures:
                m_type = m.get("type", "ALTRO")
                if m_type not in measures_by_type:
                    measures_by_type[m_type] = []
                measures_by_type[m_type].append(m)

            type_order = ['DPI', 'PROCEDURA', 'FORMAZIONE', 'TECNICA', 'ORGANIZZATIVA']
            for m_type in type_order:
                if m_type in measures_by_type:
                    all_measures_rt.add(f"\n{m_type}:", bold=True, underline=True)
                    all_measures_rt.add("\a")
                    for m in measures_by_type[m_type]:
                        all_measures_rt.add(f"  • [{m['code']}] {m['description']}")
                        if m.get("mandatory"):
                            all_measures_rt.add(" ★", color='FF0000')
                        all_measures_rt.add("\a")
        else:
            all_measures_rt.add("Nessuna misura preventiva definita.")
        context["all_measures_text"] = all_measures_rt

        # Render template
        doc.render(context)

        # Save to buffer
        docx_buffer = io.BytesIO()
        doc.save(docx_buffer)
        docx_buffer.seek(0)

        return docx_buffer.read()


# Utility function for quick generation
async def generate_dvr_pdf(canvas_id: str, db: AsyncSession) -> bytes:
    """Quick helper to generate PDF."""
    generator = DocumentGenerator(canvas_id, db)
    return await generator.generate_pdf()


async def generate_dvr_docx(canvas_id: str, db: AsyncSession) -> bytes:
    """Quick helper to generate DOCX."""
    generator = DocumentGenerator(canvas_id, db)
    return await generator.generate_docx()
