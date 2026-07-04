from __future__ import annotations

from fastapi import APIRouter

from app.domain.domain_constants import ALLOWED_LANGUAGES, DIFFICULTIES, TOPICS

router = APIRouter(tags=["system"])


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/config")
def get_config():
    return {"languages": sorted(ALLOWED_LANGUAGES), "topics": sorted(TOPICS), "difficulties": sorted(DIFFICULTIES)}

