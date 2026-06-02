import logging
from typing import Any

import httpx

from app.core.config import get_settings


logger = logging.getLogger(__name__)


async def post_to_ai_service(path: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.post(f"{settings.ai_service_url}{path}", json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as exc:
        logger.warning("AI service call failed for %s: %s", path, exc)
        return None
