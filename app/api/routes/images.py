from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import db_dep
from app.schemas.image import ImageOut, ImageKind
from app.services.storage import save_upload

router = APIRouter(prefix='/images', tags=['images'])


@router.post('/upload', response_model=ImageOut)
async def upload_image(
    kind: ImageKind,
    file: UploadFile = File(...),
    db: AsyncIOMotorDatabase = Depends(db_dep),
):
    try:
        url, size_bytes, width, height = await save_upload(file, kind=kind)
    except ValueError as e:
        msg = str(e)
        if msg.startswith('Unsupported media type'):
            raise HTTPException(status_code=415, detail=msg)
        if msg.startswith('Payload too large'):
            raise HTTPException(status_code=413, detail=msg)
        raise HTTPException(status_code=400, detail=msg)

    # Derive local path from url
    filename = url.split('/static/uploads/', 1)[-1]
    local_path = f"data/uploads/{filename}"

    doc = {
        'kind': kind,
        'url': url,
        'local_path': local_path,
        'content_type': file.content_type,
        'size_bytes': size_bytes,
        'meta': {'width': width, 'height': height},
        'created_at': datetime.utcnow(),
    }
    res = await db.images.insert_one(doc)
    doc['_id'] = res.inserted_id
    # Flatten meta for response
    doc['width'] = width
    doc['height'] = height
    return doc
