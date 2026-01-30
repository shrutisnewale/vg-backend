from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import db_dep
from app.core.ids import oid, oid_str
from app.schemas.analysis import (
    AnalysisCreate, AnalysisOut, AnalysisListItem,
    ApproveRequest, ReviseRequest
)
from app.services.analysis_jobs import enqueue_analysis

router = APIRouter(prefix='/analyses', tags=['analyses'])

ALLOWED_REASON_CODES = {'lighting', 'color', 'fit', 'background', 'cropping', 'quality'}


@router.post('', response_model=dict)
async def create_analysis(payload: AnalysisCreate, db: AsyncIOMotorDatabase = Depends(db_dep)):
    # Validate product
    try:
        product_id = oid(payload.product_id)
        brand_image_id = oid(payload.brand_image_id)
        customer_image_id = oid(payload.customer_image_id)
    except ValueError:
        raise HTTPException(status_code=400, detail='Invalid id(s)')

    product = await db.products.find_one({'_id': product_id})
    if not product:
        raise HTTPException(status_code=404, detail='Product not found')

    brand_img = await db.images.find_one({'_id': brand_image_id})
    cust_img = await db.images.find_one({'_id': customer_image_id})
    if not brand_img or not cust_img:
        raise HTTPException(status_code=404, detail='Image not found')
    if brand_img.get('kind') != 'brand':
        raise HTTPException(status_code=400, detail='brand_image_id must be kind=brand')
    if cust_img.get('kind') != 'customer':
        raise HTTPException(status_code=400, detail='customer_image_id must be kind=customer')

    now = datetime.utcnow()
    doc = {
        'product_id': product_id,
        'title': payload.title,
        'brand_image_id': brand_image_id,
        'customer_image_id': customer_image_id,
        'status': 'queued',
        'result': None,
        'review': {
            'decision': 'pending',
            'reason_codes': [],
            'notes': None,
            'reviewed_at': None,
        },
        'error': None,
        'created_at': now,
        'updated_at': now,
    }
    res = await db.analyses.insert_one(doc)
    analysis_id = oid_str(res.inserted_id)

    # Enqueue async computation (MVP: in-process task)
    enqueue_analysis(db, analysis_id)

    return {
        'id': analysis_id,
        'status': 'queued',
        'review': {'decision': 'pending'},
        'created_at': now.isoformat() + 'Z'
    }


@router.get('', response_model=dict)
async def list_analyses(
    status: Optional[str] = Query(default=None),
    decision: Optional[str] = Query(default=None),
    product_id: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: Optional[str] = Query(default=None),
    db: AsyncIOMotorDatabase = Depends(db_dep),
):
    q = {}
    if status:
        q['status'] = status
    if decision:
        q['review.decision'] = decision
    if product_id:
        try:
            q['product_id'] = oid(product_id)
        except ValueError:
            raise HTTPException(status_code=400, detail='Invalid product_id')

    if cursor:
        try:
            q['_id'] = {'$lt': oid(cursor)}
        except ValueError:
            raise HTTPException(status_code=400, detail='Invalid cursor')

    items = []
    async for doc in db.analyses.find(q).sort('_id', -1).limit(limit):
        prod = await db.products.find_one({'_id': doc['product_id']}, {'name': 1})
        product = {'id': oid_str(doc['product_id']), 'name': (prod or {}).get('name', 'Unknown')}
        result = doc.get('result') or {}
        items.append({
            '_id': oid_str(doc['_id']),
            'status': doc['status'],
            'created_at': doc['created_at'],
            'updated_at': doc['updated_at'],
            'product': product,
            'gap_score': result.get('gap_score'),
            'risk_level': result.get('risk_level'),
            'decision': (doc.get('review') or {}).get('decision', 'pending')
        })

    next_cursor = items[-1]['_id'] if len(items) == limit else None
    return {'items': items, 'next_cursor': next_cursor}


@router.get('/{analysis_id}', response_model=AnalysisOut)
async def get_analysis(analysis_id: str, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        _id = oid(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail='Invalid analysis id')

    doc = await db.analyses.find_one({'_id': _id})
    if not doc:
        raise HTTPException(status_code=404, detail='Analysis not found')

    prod = await db.products.find_one({'_id': doc['product_id']}, {'name': 1, 'sku': 1, 'category': 1})
    brand = await db.images.find_one({'_id': doc['brand_image_id']})
    cust = await db.images.find_one({'_id': doc['customer_image_id']})

    doc['product'] = {'id': oid_str(doc['product_id']), 'name': (prod or {}).get('name', 'Unknown')}
    doc['images'] = {
        'brand': {'id': oid_str(doc['brand_image_id']), 'url': (brand or {}).get('url')},
        'customer': {'id': oid_str(doc['customer_image_id']), 'url': (cust or {}).get('url')},
    }
    # ensure review keys exist
    if 'review' not in doc or not doc['review']:
        doc['review'] = {'decision': 'pending', 'reason_codes': [], 'notes': None, 'reviewed_at': None}
    return doc


@router.post('/{analysis_id}/approve', response_model=dict)
async def approve(analysis_id: str, payload: ApproveRequest, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        _id = oid(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail='Invalid analysis id')

    analysis = await db.analyses.find_one({'_id': _id})
    if not analysis:
        raise HTTPException(status_code=404, detail='Analysis not found')
    if analysis.get('status') != 'completed':
        raise HTTPException(status_code=409, detail='Cannot review until analysis is completed')

    now = datetime.utcnow()
    await db.analyses.update_one(
        {'_id': _id},
        {'$set': {
            'review.decision': 'approved',
            'review.notes': payload.notes,
            'review.reason_codes': [],
            'review.reviewed_at': now,
            'updated_at': now
        }}
    )
    return {'id': analysis_id, 'review': {'decision': 'approved', 'notes': payload.notes, 'reviewed_at': now.isoformat() + 'Z'}}


@router.post('/{analysis_id}/revise', response_model=dict)
async def revise(analysis_id: str, payload: ReviseRequest, db: AsyncIOMotorDatabase = Depends(db_dep)):
    try:
        _id = oid(analysis_id)
    except ValueError:
        raise HTTPException(status_code=400, detail='Invalid analysis id')

    analysis = await db.analyses.find_one({'_id': _id})
    if not analysis:
        raise HTTPException(status_code=404, detail='Analysis not found')
    if analysis.get('status') != 'completed':
        raise HTTPException(status_code=409, detail='Cannot review until analysis is completed')

    bad = [c for c in payload.reason_codes if c not in ALLOWED_REASON_CODES]
    if bad:
        raise HTTPException(status_code=400, detail=f'Invalid reason_codes: {bad}')

    now = datetime.utcnow()
    await db.analyses.update_one(
        {'_id': _id},
        {'$set': {
            'review.decision': 'needs_revision',
            'review.reason_codes': payload.reason_codes,
            'review.notes': payload.notes,
            'review.reviewed_at': now,
            'updated_at': now
        }}
    )
    return {'id': analysis_id, 'review': {'decision': 'needs_revision', 'reason_codes': payload.reason_codes, 'notes': payload.notes, 'reviewed_at': now.isoformat() + 'Z'}}
