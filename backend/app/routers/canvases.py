from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
from uuid import UUID
import os
import uuid
import math
from PIL import Image
import fitz  # PyMuPDF

from app.database import get_db
from app.models import Canvas, SmartAsset
from app.schemas import CanvasCreate, CanvasResponse, CanvasUpdate, CalibrationData
from app.config import get_settings

router = APIRouter()
settings = get_settings()


def convert_pdf_to_image(pdf_path: str, output_path: str, page_num: int = 0, dpi: int = 200) -> tuple[int, int, int]:
    """
    Convert a PDF page to PNG image.
    Returns: (width, height, total_pages)
    """
    doc = fitz.open(pdf_path)
    total_pages = len(doc)

    if page_num >= total_pages:
        page_num = 0

    page = doc[page_num]

    # Render at specified DPI
    mat = fitz.Matrix(dpi / 72, dpi / 72)
    pix = page.get_pixmap(matrix=mat)

    # Save as PNG
    pix.save(output_path)

    width, height = pix.width, pix.height
    doc.close()

    return width, height, total_pages


@router.post("/canvases", response_model=CanvasResponse)
async def create_canvas(
    name: str = Form(...),
    description: str = Form(None),
    image: UploadFile = File(...),
    page: int = Form(0),
    dpi: int = Form(200),
    db: AsyncSession = Depends(get_db)
):
    """Upload a floor plan image or PDF and create a new canvas."""
    allowed_types = ["image/jpeg", "image/png", "image/jpg", "application/pdf"]

    if image.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Only JPG/PNG images or PDF files are allowed")

    file_id = uuid.uuid4()
    is_pdf = image.content_type == "application/pdf"

    # Save original file
    original_ext = image.filename.split(".")[-1].lower()
    original_filename = f"{file_id}_original.{original_ext}"
    original_path = os.path.join(settings.upload_dir, original_filename)

    content = await image.read()
    with open(original_path, "wb") as f:
        f.write(content)

    # Process based on file type
    if is_pdf:
        # Convert PDF to image
        output_filename = f"{file_id}.png"
        output_path = os.path.join(settings.upload_dir, output_filename)

        try:
            width, height, total_pages = convert_pdf_to_image(original_path, output_path, page, dpi)
        except Exception as e:
            # Clean up original file on error
            if os.path.exists(original_path):
                os.remove(original_path)
            raise HTTPException(status_code=400, detail=f"Failed to process PDF: {str(e)}")

        image_path = f"/uploads/{output_filename}"

        # Store PDF info in description or create separate field
        pdf_info = f"[PDF: {total_pages} pages, page {page + 1}, {dpi} DPI]"
        if description:
            description = f"{description}\n{pdf_info}"
        else:
            description = pdf_info

    else:
        # Regular image processing
        output_filename = f"{file_id}.{original_ext}"
        output_path = os.path.join(settings.upload_dir, output_filename)

        # Just rename if same, or copy
        os.rename(original_path, output_path)

        with Image.open(output_path) as img:
            width, height = img.size

        image_path = f"/uploads/{output_filename}"

    # Create canvas record
    canvas = Canvas(
        name=name,
        description=description,
        image_path=image_path,
        image_width=width,
        image_height=height
    )

    db.add(canvas)
    await db.commit()

    # Reload with relationships
    result = await db.execute(
        select(Canvas)
        .options(selectinload(Canvas.assets).selectinload(SmartAsset.asset_type))
        .where(Canvas.id == canvas.id)
    )
    return result.scalar_one()


@router.get("/pdf-info")
async def get_pdf_info(file_path: str = Query(...)):
    """Get information about a PDF file (number of pages, etc.)."""
    full_path = os.path.join(settings.upload_dir, file_path.replace("/uploads/", ""))

    if not os.path.exists(full_path) or not full_path.endswith('.pdf'):
        raise HTTPException(status_code=404, detail="PDF not found")

    try:
        doc = fitz.open(full_path)
        info = {
            "total_pages": len(doc),
            "pages": []
        }

        for i, page in enumerate(doc):
            rect = page.rect
            info["pages"].append({
                "page_num": i,
                "width": rect.width,
                "height": rect.height
            })

        doc.close()
        return info
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read PDF: {str(e)}")


@router.get("/canvases", response_model=List[CanvasResponse])
async def list_canvases(db: AsyncSession = Depends(get_db)):
    """List all canvases."""
    result = await db.execute(
        select(Canvas)
        .options(selectinload(Canvas.assets).selectinload(SmartAsset.asset_type))
        .order_by(Canvas.created_at.desc())
    )
    return result.scalars().all()


@router.get("/canvases/{canvas_id}", response_model=CanvasResponse)
async def get_canvas(canvas_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a specific canvas with all its assets."""
    result = await db.execute(
        select(Canvas)
        .options(selectinload(Canvas.assets).selectinload(SmartAsset.asset_type))
        .where(Canvas.id == canvas_id)
    )
    canvas = result.scalar_one_or_none()

    if not canvas:
        raise HTTPException(status_code=404, detail="Canvas not found")

    return canvas


@router.put("/canvases/{canvas_id}", response_model=CanvasResponse)
async def update_canvas(
    canvas_id: UUID,
    update_data: CanvasUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update canvas metadata."""
    result = await db.execute(select(Canvas).where(Canvas.id == canvas_id))
    canvas = result.scalar_one_or_none()

    if not canvas:
        raise HTTPException(status_code=404, detail="Canvas not found")

    for field, value in update_data.model_dump(exclude_unset=True).items():
        setattr(canvas, field, value)

    await db.commit()

    # Reload with relationships
    result = await db.execute(
        select(Canvas)
        .options(selectinload(Canvas.assets).selectinload(SmartAsset.asset_type))
        .where(Canvas.id == canvas_id)
    )
    return result.scalar_one()


@router.post("/canvases/{canvas_id}/calibrate", response_model=CanvasResponse)
async def calibrate_canvas(
    canvas_id: UUID,
    calibration: CalibrationData,
    db: AsyncSession = Depends(get_db)
):
    """
    Set the scale calibration for a canvas.
    User provides two points and the real-world distance between them in meters.
    """
    result = await db.execute(select(Canvas).where(Canvas.id == canvas_id))
    canvas = result.scalar_one_or_none()

    if not canvas:
        raise HTTPException(status_code=404, detail="Canvas not found")

    # Calculate pixel distance between the two points
    pixel_distance = math.sqrt(
        (calibration.point_2_x - calibration.point_1_x) ** 2 +
        (calibration.point_2_y - calibration.point_1_y) ** 2
    )

    # Calculate scale: pixels per meter
    scale_px_per_meter = pixel_distance / calibration.distance_meters

    # Update canvas
    canvas.calibration_point_1_x = calibration.point_1_x
    canvas.calibration_point_1_y = calibration.point_1_y
    canvas.calibration_point_2_x = calibration.point_2_x
    canvas.calibration_point_2_y = calibration.point_2_y
    canvas.calibration_distance_meters = calibration.distance_meters
    canvas.scale_px_per_meter = scale_px_per_meter

    await db.commit()

    # Reload with relationships
    result = await db.execute(
        select(Canvas)
        .options(selectinload(Canvas.assets).selectinload(SmartAsset.asset_type))
        .where(Canvas.id == canvas_id)
    )
    return result.scalar_one()


@router.delete("/canvases/{canvas_id}")
async def delete_canvas(canvas_id: UUID, db: AsyncSession = Depends(get_db)):
    """Delete a canvas and all its assets."""
    result = await db.execute(select(Canvas).where(Canvas.id == canvas_id))
    canvas = result.scalar_one_or_none()

    if not canvas:
        raise HTTPException(status_code=404, detail="Canvas not found")

    # Delete the image file
    if canvas.image_path:
        file_path = canvas.image_path.replace("/uploads/", settings.upload_dir + "/")
        if os.path.exists(file_path):
            os.remove(file_path)

    await db.delete(canvas)
    await db.commit()

    return {"message": "Canvas deleted successfully"}
