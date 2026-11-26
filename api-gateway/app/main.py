from collections import defaultdict, deque
import time

import httpx
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic_settings import BaseSettings


class GatewaySettings(BaseSettings):
    MEMBERSHIP_SERVICE_URL: str = "http://membership-service:8001"
    BOOKING_SERVICE_URL: str = "http://booking-service:8002"
    NOTIFICATION_SERVICE_URL: str = "http://notification-service:8003"
    RATE_LIMIT_PER_MIN: int = 100


settings = GatewaySettings()

app = FastAPI(
    title="FitPulse OS — API Gateway",
    version="1.0.0",
    description="Centralna brama API systemu FitPulse OS (routing, rate limiting, agregacja health-check).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prosty in-memory rate limiter (WNF-06: max 100 req/min/IP)
_request_log: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path == "/health":
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = _request_log[client_ip]
    while window and now - window[0] > 60.0:
        window.popleft()

    if len(window) >= settings.RATE_LIMIT_PER_MIN:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Przekroczono limit żądań (100 req/min). Spróbuj ponownie za chwilę."},
        )
    window.append(now)
    return await call_next(request)


def resolve_upstream(path: str) -> str | None:
    if path.startswith(("auth", "plans", "memberships")):
        return settings.MEMBERSHIP_SERVICE_URL
    if path.startswith(("gyms", "classes", "schedule", "bookings")):
        return settings.BOOKING_SERVICE_URL
    if path.startswith("notifications"):
        return settings.NOTIFICATION_SERVICE_URL
    return None


@app.get("/health", tags=["System"])
async def gateway_health():
    services = {
        "membership-service": f"{settings.MEMBERSHIP_SERVICE_URL}/health",
        "booking-service": f"{settings.BOOKING_SERVICE_URL}/health",
        "notification-service": f"{settings.NOTIFICATION_SERVICE_URL}/health",
    }
    statuses = {}
    async with httpx.AsyncClient(timeout=3.0) as client:
        for name, url in services.items():
            try:
                resp = await client.get(url)
                statuses[name] = "ok" if resp.status_code == 200 else f"error ({resp.status_code})"
            except httpx.HTTPError:
                statuses[name] = "unreachable"
    overall = "ok" if all(v == "ok" for v in statuses.values()) else "degraded"
    return {"status": overall, "gateway": "ok", "services": statuses}


@app.api_route(
    "/api/v1/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    tags=["Proxy"],
)
async def proxy_request(path: str, request: Request):
    upstream = resolve_upstream(path)
    if not upstream:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": f"Nieznana trasa API Gateway: /api/v1/{path}"},
        )

    target_url = f"{upstream}/api/v1/{path}"
    query = request.url.query
    if query:
        target_url = f"{target_url}?{query}"

    headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in ("host", "content-length", "connection")
    }
    body = await request.body()

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            upstream_resp = await client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body,
            )
    except httpx.HTTPError as exc:
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={"detail": f"Usługa docelowa jest tymczasowo niedostępna: {exc}"},
        )

    excluded = {"content-encoding", "transfer-encoding", "connection"}
    resp_headers = {k: v for k, v in upstream_resp.headers.items() if k.lower() not in excluded}
    return Response(
        content=upstream_resp.content,
        status_code=upstream_resp.status_code,
        headers=resp_headers,
    )
