from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import db_dep
from app.schemas.product import ProductCreate, ProductOut
from app.core.ids import oid, oid_str

router = APIRouter(prefix='/products', tags=['products'])


@router.post('', response_model=ProductOut)
async def create_product(payload: ProductCreate, db: AsyncIOMotorDatabase = Depends(db_dep)):
    now = datetime.utcnow()
    doc = {
        'name': payload.name,
        'sku': payload.sku,
        'category': payload.category,
        'created_at': now,
        'updated_at': now,
    }
    res = await db.products.insert_one(doc)
    doc['_id'] = res.inserted_id
    return doc


@router.get('', response_model=dict)
async def list_products(
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: Optional[str] = Query(default=None),
    db: AsyncIOMotorDatabase = Depends(db_dep),
):
    q = {}
    if search:
        q['name'] = {'$regex': search, '$options': 'i'}
    if cursor:
        # cursor is an ObjectId string of last item
        try:
            q['_id'] = {'$lt': oid(cursor)}
        except ValueError:
            raise HTTPException(status_code=400, detail='Invalid cursor')

    items = []
    async for doc in db.products.find(q).sort('_id', -1).limit(limit):
        doc['_id'] = oid_str(doc['_id'])
        items.append(doc)

    next_cursor = items[-1]['_id'] if len(items) == limit else None
    return {'items': items, 'next_cursor': next_cursor}


@router.get('/{product_id}', response_model=ProductOut)
async def get_product(product_id: str, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        _id = oid(product_id)
    except ValueError:
        raise HTTPException(status_code=400, detail='Invalid product id')
    doc = await db.products.find_one({'_id': _id})
    if not doc:
        raise HTTPException(status_code=404, detail='Product not found')
    return doc
