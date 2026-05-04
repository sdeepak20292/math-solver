from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.ocr.extractor import extract_question_from_image

router = APIRouter()


@router.post("/extract-question")
async def extract_question(image: UploadFile = File(...)):
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")

    try:
        return extract_question_from_image(image_bytes, image.filename or "")
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
