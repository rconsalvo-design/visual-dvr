"""
Image Compositor Service
Draws asset icons on floor plan images for DVR PDF generation.
Uses Pillow to composite the floor plan with asset markers.
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from typing import List, Tuple, Optional
import io
import base64
import math

# Asset type to color mapping
ASSET_COLORS = {
    'fire-extinguisher': '#EF4444',  # Red
    'user': '#3B82F6',               # Blue
    'forklift': '#F59E0B',           # Amber
    'volume-high': '#8B5CF6',        # Purple
    'flask': '#10B981',              # Emerald
    'door-open': '#6366F1',          # Indigo
    'bolt': '#EC4899',               # Pink
    'ruler': '#6B7280',              # Gray
}

# Risk level colors for interference highlighting
RISK_COLORS = {
    'critical': '#DC2626',
    'high': '#EA580C',
    'medium': '#CA8A04',
    'low': '#22C55E',
}


class ImageCompositor:
    """Composites floor plan images with asset markers for DVR generation."""

    def __init__(self, uploads_dir: str = "/app/uploads"):
        self.uploads_dir = Path(uploads_dir)
        self.marker_size = 30  # Diameter of asset markers in pixels
        self.font_size = 12

    def load_floor_plan(self, image_path: str) -> Image.Image:
        """Load the floor plan image."""
        # Handle paths that start with /uploads/ (from DB)
        if image_path.startswith("/uploads/"):
            image_path = image_path[len("/uploads/"):]
        full_path = self.uploads_dir / image_path
        if not full_path.exists():
            raise FileNotFoundError(f"Floor plan not found: {full_path}")
        return Image.open(full_path).convert("RGBA")

    def draw_asset_marker(
        self,
        draw: ImageDraw.ImageDraw,
        x: float,
        y: float,
        color: str,
        label: Optional[str] = None,
        alert_level: Optional[str] = None
    ) -> None:
        """Draw a single asset marker at the specified position."""
        radius = self.marker_size // 2

        # Determine border color based on alert level
        border_color = RISK_COLORS.get(alert_level, color) if alert_level else color
        border_width = 4 if alert_level else 2

        # Draw outer circle (border)
        draw.ellipse(
            [x - radius, y - radius, x + radius, y + radius],
            fill='white',
            outline=border_color,
            width=border_width
        )

        # Draw inner filled circle
        inner_radius = radius - 4
        draw.ellipse(
            [x - inner_radius, y - inner_radius, x + inner_radius, y + inner_radius],
            fill=color,
            outline=color
        )

        # Draw label if provided
        if label:
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", self.font_size)
            except:
                font = ImageFont.load_default()

            # Position label below marker
            text_bbox = draw.textbbox((0, 0), label, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_x = x - text_width // 2
            text_y = y + radius + 4

            # Draw text background
            padding = 2
            draw.rectangle(
                [text_x - padding, text_y - padding,
                 text_x + text_width + padding, text_y + self.font_size + padding],
                fill='white',
                outline=color
            )
            draw.text((text_x, text_y), label, fill='black', font=font)

    def draw_influence_radius(
        self,
        draw: ImageDraw.ImageDraw,
        x: float,
        y: float,
        radius_pixels: float,
        color: str,
        alert_level: Optional[str] = None
    ) -> None:
        """Draw an influence radius circle around an asset."""
        fill_color = RISK_COLORS.get(alert_level, color) if alert_level else color

        # Convert hex to RGBA with transparency
        r = int(fill_color[1:3], 16)
        g = int(fill_color[3:5], 16)
        b = int(fill_color[5:7], 16)
        fill_rgba = (r, g, b, 40)  # 40/255 ~ 15% opacity

        draw.ellipse(
            [x - radius_pixels, y - radius_pixels,
             x + radius_pixels, y + radius_pixels],
            fill=fill_rgba,
            outline=fill_color,
            width=2
        )

    def draw_interference_line(
        self,
        draw: ImageDraw.ImageDraw,
        x1: float, y1: float,
        x2: float, y2: float,
        risk_level: str
    ) -> None:
        """Draw a line between two interfering assets."""
        color = RISK_COLORS.get(risk_level, '#EF4444')
        draw.line([(x1, y1), (x2, y2)], fill=color, width=3)

        # Draw midpoint marker
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        draw.ellipse(
            [mid_x - 5, mid_y - 5, mid_x + 5, mid_y + 5],
            fill=color
        )

    def composite_floor_plan(
        self,
        image_path: str,
        assets: List[dict],
        interferences: List[dict] = None,
        scale_px_per_meter: float = None,
        show_influence_radius: bool = True,
        show_labels: bool = True,
        show_interference_lines: bool = True
    ) -> Image.Image:
        """
        Create a composite image of floor plan with all assets marked.

        Args:
            image_path: Path to floor plan image
            assets: List of asset dicts with pos_x, pos_y, asset_type info
            interferences: List of interference dicts with source/target positions
            scale_px_per_meter: Scale factor for radius calculation
            show_influence_radius: Whether to draw influence circles
            show_labels: Whether to show asset labels
            show_interference_lines: Whether to draw lines between interfering assets

        Returns:
            PIL Image with composited assets
        """
        # Load base image
        img = self.load_floor_plan(image_path)

        # Create a transparent overlay for influence circles
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)

        # Draw influence radius circles first (behind markers)
        if show_influence_radius and scale_px_per_meter:
            for asset in assets:
                radius_meters = asset.get('custom_influence_radius_meters') or \
                               asset.get('asset_type', {}).get('default_influence_radius_meters', 0)
                if radius_meters > 0:
                    radius_pixels = radius_meters * scale_px_per_meter
                    color = asset.get('asset_type', {}).get('color', '#3B82F6')
                    alert_level = asset.get('alert_level')

                    self.draw_influence_radius(
                        overlay_draw,
                        asset['pos_x'],
                        asset['pos_y'],
                        radius_pixels,
                        color,
                        alert_level
                    )

        # Composite overlay onto base image
        img = Image.alpha_composite(img, overlay)
        draw = ImageDraw.Draw(img)

        # Draw interference lines
        if show_interference_lines and interferences:
            for interference in interferences:
                self.draw_interference_line(
                    draw,
                    interference['source_x'], interference['source_y'],
                    interference['target_x'], interference['target_y'],
                    interference.get('risk_level', 'medium')
                )

        # Draw asset markers on top
        for asset in assets:
            icon_name = asset.get('asset_type', {}).get('icon_name', 'user')
            color = asset.get('asset_type', {}).get('color', '#3B82F6')
            label = asset.get('asset_type', {}).get('name') if show_labels else None
            alert_level = asset.get('alert_level')

            self.draw_asset_marker(
                draw,
                asset['pos_x'],
                asset['pos_y'],
                color,
                label,
                alert_level
            )

        return img

    def to_base64(self, img: Image.Image, format: str = "PNG") -> str:
        """Convert PIL Image to base64 string for embedding in HTML."""
        buffer = io.BytesIO()
        img.save(buffer, format=format)
        buffer.seek(0)
        return base64.b64encode(buffer.read()).decode('utf-8')

    def save_composite(
        self,
        img: Image.Image,
        output_path: str,
        format: str = "PNG"
    ) -> str:
        """Save composite image to file."""
        output_full = self.uploads_dir / output_path
        output_full.parent.mkdir(parents=True, exist_ok=True)
        img.save(output_full, format=format)
        return str(output_full)


# Singleton instance
image_compositor = ImageCompositor()
