from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=['health'])


@router.get('/health')
async def health():
    return {'ok': True, 'service': 'vegai-backend', 'version': '0.1.0'}
