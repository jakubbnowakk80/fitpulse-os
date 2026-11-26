import asyncio
import time
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest

GATEWAY_URL = "http://localhost:8000"
MEMBERSHIP_URL = "http://localhost:8001"
BOOKING_URL = "http://localhost:8002"


async def register_and_login(
    client: httpx.AsyncClient,
    prefix: str = "user",
    base_url: str = GATEWAY_URL,
) -> tuple[str, dict]:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@fitpulse.pl"
    password = "Password123!"
    reg = await client.post(
        f"{base_url}/api/v1/auth/register",
        json={"imie": "Jan", "nazwisko": "Testowy", "email": email, "haslo": password},
    )
    assert reg.status_code == 201, reg.text

    login = await client.post(
        f"{base_url}/api/v1/auth/login",
        json={"email": email, "haslo": password},
    )
    assert login.status_code == 200, login.text
    data = login.json()
    return data["access_token"], data["user"]


async def login_seed(
    client: httpx.AsyncClient,
    email: str,
    password: str,
    base_url: str = GATEWAY_URL,
) -> str:
    resp = await client.post(
        f"{base_url}/api/v1/auth/login",
        json={"email": email, "haslo": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_gateway_health_all_services_ok():
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{GATEWAY_URL}/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["services"]["membership-service"] == "ok"
        assert body["services"]["booking-service"] == "ok"
        assert body["services"]["notification-service"] == "ok"


@pytest.mark.asyncio
async def test_rbac_blocks_client_from_creating_plan():
    async with httpx.AsyncClient(timeout=10.0) as client:
        token, _ = await register_and_login(client, "rbac")
        resp = await client.post(
            f"{GATEWAY_URL}/api/v1/plans",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "nazwa": "Nieautoryzowany Plan",
                "typ_karnetu": "MULTI_CLUB",
                "cena": 99.00,
                "waznosc_w_dniach": 30,
            },
        )
        assert resp.status_code == 403


@pytest.mark.asyncio
async def test_booking_rejected_without_active_membership():
    async with httpx.AsyncClient(timeout=10.0) as client:
        token, _ = await register_and_login(client, "no_pass")
        sched_resp = await client.get(f"{GATEWAY_URL}/api/v1/schedule")
        assert sched_resp.status_code == 200
        schedule_id = sched_resp.json()[0]["id_harmonogramu"]

        book_resp = await client.post(
            f"{GATEWAY_URL}/api/v1/bookings",
            headers={"Authorization": f"Bearer {token}"},
            json={"id_harmonogramu": schedule_id},
        )
        assert book_resp.status_code == 403


@pytest.mark.asyncio
async def test_full_purchase_booking_cancel_and_rabbitmq_notifications():
    async with httpx.AsyncClient(timeout=10.0) as client:
        token, _ = await register_and_login(client, "e2e")
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Zakup karnetu
        p1 = await client.post(
            f"{GATEWAY_URL}/api/v1/memberships/purchase",
            headers=headers,
            json={"id_karnetu": 2},
        )
        assert p1.status_code == 201, p1.text

        # 2. Ponowny zakup kolidującego karnetu -> 409 Conflict
        p2 = await client.post(
            f"{GATEWAY_URL}/api/v1/memberships/purchase",
            headers=headers,
            json={"id_karnetu": 1},
        )
        assert p2.status_code == 409

        # 3. Rezerwacja zajęć
        sched_resp = await client.get(f"{GATEWAY_URL}/api/v1/schedule?only_available=true")
        schedule_id = sched_resp.json()[0]["id_harmonogramu"]
        b1 = await client.post(
            f"{GATEWAY_URL}/api/v1/bookings",
            headers=headers,
            json={"id_harmonogramu": schedule_id},
        )
        assert b1.status_code == 201, b1.text
        booking_id = b1.json()["id_rezerwacji"]

        # 4. Duplikat rezerwacji -> 409 Conflict
        b_dup = await client.post(
            f"{GATEWAY_URL}/api/v1/bookings",
            headers=headers,
            json={"id_harmonogramu": schedule_id},
        )
        assert b_dup.status_code == 409

        # 5. Anulowanie rezerwacji
        cancel = await client.delete(f"{GATEWAY_URL}/api/v1/bookings/{booking_id}", headers=headers)
        assert cancel.status_code == 200
        assert cancel.json()["status"] == "ANULOWANA"

        # 6. Ponowna rezerwacja po anulowaniu (weryfikacja poprawki BUG-02 / reaktywacja rekordu)
        b_rebook = await client.post(
            f"{GATEWAY_URL}/api/v1/bookings",
            headers=headers,
            json={"id_harmonogramu": schedule_id},
        )
        assert b_rebook.status_code == 201, b_rebook.text

        # 7. Weryfikacja asynchronicznych powiadomień (RabbitMQ -> notification-service)
        await asyncio.sleep(1.0)
        notifs = await client.get(f"{GATEWAY_URL}/api/v1/notifications/my", headers=headers)
        assert notifs.status_code == 200
        event_types = {n["typ_zdarzenia"] for n in notifs.json()}
        assert "membership.purchased" in event_types
        assert "booking.created" in event_types
        assert "booking.cancelled" in event_types


@pytest.mark.asyncio
async def test_concurrency_no_overbooking_100_requests_on_last_seat():
    """WNF-03 / RYZ-01: 100 klientów próbuje równocześnie zarezerwować 1 wolne miejsce."""
    limits = httpx.Limits(max_connections=150, max_keepalive_connections=150)
    async with httpx.AsyncClient(timeout=30.0, limits=limits) as client:
        # Kierujemy ruch bezpośrednio do mikroserwisów, aby zasymulować 100 niezależnych adresów IP
        # (bez blokady rate limitera 100 req/min/IP w API Gateway).
        admin_token = await login_seed(client, "admin@fitpulse.pl", "admin123", base_url=MEMBERSHIP_URL)
        start = datetime.now(timezone.utc) + timedelta(days=5)
        end = start + timedelta(hours=1)

        # Admin tworzy zajęcia z limitem dokładnie 1 miejsca
        sched = await client.post(
            f"{BOOKING_URL}/api/v1/schedule",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "id_zajec": 1,
                "id_silowni": 1,
                "id_trenera": 1,
                "data_rozpoczecia": start.isoformat(),
                "data_zakonczenia": end.isoformat(),
                "limit_miejsc": 1,
            },
        )
        assert sched.status_code == 201, sched.text
        schedule_id = sched.json()["id_harmonogramu"]

        # Przygotowanie 100 kont klientów z aktywnym karnetem
        tokens: list[str] = []
        for i in range(100):
            tok, _ = await register_and_login(client, f"race_{i}", base_url=MEMBERSHIP_URL)
            buy = await client.post(
                f"{MEMBERSHIP_URL}/api/v1/memberships/purchase",
                headers={"Authorization": f"Bearer {tok}"},
                json={"id_karnetu": 2},
            )
            assert buy.status_code == 201, buy.text
            tokens.append(tok)

        # Równoczesne uderzenie 100 żądań na 1 wolne miejsce
        async def try_book(tok: str) -> int:
            r = await client.post(
                f"{BOOKING_URL}/api/v1/bookings",
                headers={"Authorization": f"Bearer {tok}"},
                json={"id_harmonogramu": schedule_id},
            )
            return r.status_code

        t0 = time.perf_counter()
        results = await asyncio.gather(*(try_book(t) for t in tokens))
        elapsed = time.perf_counter() - t0
        print(f"\n[WNF-03] 100 równoczesnych rezerwacji zakończone w {elapsed:.2f}s")

        # Dokładnie 1 osoba dostaje 201 Created, pozostałe 99 dostają 409 Conflict (0% overbookingu)
        assert results.count(201) == 1, f"Oczekiwano dokładnie 1 rezerwacji, otrzymano: {results}"
        assert results.count(409) == 99, f"Oczekiwano 99 odrzuceń (409), otrzymano: {results}"


@pytest.mark.asyncio
async def test_gateway_rate_limit_blocks_excess_but_allows_health():
    """WNF-06 / BUG-04: Przekroczenie 100 req/min/IP zwraca 429, ale sonda /health nadal zwraca 200."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        got_429 = False
        for _ in range(105):
            resp = await client.get(f"{GATEWAY_URL}/api/v1/plans")
            if resp.status_code == 429:
                got_429 = True
                break
        assert got_429, "Rate limiter API Gateway nie zwrócił kodu 429 po przekroczeniu 100 req/min."

        # Mimo wyczerpania limitu dla IP, sonda /health musi nadal odpowiadać 200 OK
        health_resp = await client.get(f"{GATEWAY_URL}/health")
        assert health_resp.status_code == 200
        assert health_resp.json()["gateway"] == "ok"
