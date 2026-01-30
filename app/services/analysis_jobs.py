from __future__ import annotations

import asyncio
from datetime import datetime

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.ids import oid, oid_str
from app.services.analysis_engine import compute_metrics, score_and_insights
from app.core.config import settings


def risk_level_from_score(score: int) -> str:
    if score <= settings.RISK_LOW_MAX:
        return 'low'
    if score <= settings.RISK_MEDIUM_MAX:
        return 'medium'
    return 'high'


async def run_analysis(db: AsyncIOMotorDatabase, analysis_id: str) -> None:
    """Run analysis computation and persist result."""
    _id = oid(analysis_id)

    analysis = await db.analyses.find_one({'_id': _id})
    if not analysis:
        return

    # Move to processing
    await db.analyses.update_one(
        {'_id': _id},
        {'$set': {'status': 'processing', 'updated_at': datetime.utcnow()}}
    )

    try:
        brand_img = await db.images.find_one({'_id': analysis['brand_image_id']})
        cust_img = await db.images.find_one({'_id': analysis['customer_image_id']})
        if not brand_img or not cust_img:
            raise ValueError('Missing image(s)')

        brand_path = brand_img['local_path']
        cust_path = cust_img['local_path']

        metrics = compute_metrics(brand_path, cust_path)
        scored = score_and_insights(metrics)
        score = int(scored['gap_score'])

        result = {
            'gap_score': score,
            'risk_level': risk_level_from_score(score),
            'insights': scored['insights'],
            'recommendation': scored['recommendation'],
            'explainability': scored.get('explainability', {})
        }

        await db.analyses.update_one(
            {'_id': _id},
            {'$set': {'status': 'completed', 'result': result, 'updated_at': datetime.utcnow()}}
        )
    except Exception as e:
        await db.analyses.update_one(
            {'_id': _id},
            {'$set': {'status': 'failed', 'error': {'code': 'ANALYSIS_FAILED', 'message': str(e)}, 'updated_at': datetime.utcnow()}}
        )


def enqueue_analysis(db: AsyncIOMotorDatabase, analysis_id: str) -> None:
    """MVP enqueue: fire-and-forget task within the API process.

    For production, replace with Celery/RQ + Redis.
    """
    asyncio.create_task(run_analysis(db, analysis_id))
