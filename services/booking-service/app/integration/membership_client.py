import logging

import httpx
from fastapi import HTTPException, status

from app.core.config import settings

logger = logging.getLogger("booking.membership_client")


class MembershipClient:
    async def verify_active_membership(self, client_id: int) -> bool:
        url = f"{settings.MEMBERSHIP_SERVICE_URL}/api/v1/memberships/verify/{client_id}"
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                return bool(data.get("active", False))
        except httpx.HTTPError as exc:
            logger.error("Błąd komunikacji z membership-service (%s): %s", url, exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Nie można zweryfikować ważności karnetu (membership-service niedostępny).",
            )


membership_client = MembershipClient()
