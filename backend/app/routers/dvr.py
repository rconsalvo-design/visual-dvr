"""
DVR Document Generation API
Endpoints for generating DVR documents in PDF and DOCX formats.
"""

import traceback
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.database import get_db
from app.services.document_generator import DocumentGenerator

router = APIRouter()


@router.get("/canvases/{canvas_id}/dvr/pdf")
async def generate_dvr_pdf(
    canvas_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate DVR document as PDF.

    Returns the PDF file as binary response with appropriate headers
    for browser download.
    """
    try:
        generator = DocumentGenerator(str(canvas_id), db)
        pdf_bytes = await generator.generate_pdf()

        # Get canvas name for filename
        canvas_name = generator._canvas.name if generator._canvas else "dvr"
        safe_name = "".join(c for c in canvas_name if c.isalnum() or c in " -_").strip()
        filename = f"DVR_{safe_name}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"PDF generation error: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")


@router.get("/canvases/{canvas_id}/dvr/docx")
async def generate_dvr_docx(
    canvas_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Generate DVR document as Microsoft Word DOCX.

    Returns the DOCX file as binary response with appropriate headers
    for browser download.

    Note: Requires template_dvr_base.docx to exist in templates/dvr folder.
    """
    try:
        generator = DocumentGenerator(str(canvas_id), db)
        docx_bytes = await generator.generate_docx()

        # Get canvas name for filename
        canvas_name = generator._canvas.name if generator._canvas else "dvr"
        safe_name = "".join(c for c in canvas_name if c.isalnum() or c in " -_").strip()
        filename = f"DVR_{safe_name}.docx"

        return Response(
            content=docx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
    except FileNotFoundError as e:
        raise HTTPException(
            status_code=501,
            detail="DOCX template not configured. Please create template_dvr_base.docx manually in Word."
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"DOCX generation error: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"DOCX generation failed: {str(e)}")


@router.get("/canvases/{canvas_id}/dvr/preview")
async def preview_dvr_data(
    canvas_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Preview the data that will be used to generate DVR documents.
    Useful for debugging and template development.

    Returns the context dictionary without generating actual documents.
    """
    try:
        generator = DocumentGenerator(str(canvas_id), db)
        context = await generator._prepare_context()

        # Remove non-serializable items
        preview = {k: v for k, v in context.items() if not k.startswith("_")}

        return {
            "status": "ok",
            "canvas_id": str(canvas_id),
            "context": preview
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Preview failed: {str(e)}")
