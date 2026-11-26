# FitPulse OS — System Zarządzania Siecią Siłowni (MVP)

Prototyp systemu informatycznego **FitPulse OS** zrealizowany w architekturze **mikroserwisowej i sterowanej zdarzeniami (EDA)** z wykorzystaniem wzorca **Database per Service**.

## Uruchomienie całego ekosystemu (Docker Compose)

```powershell
docker compose up -d --build
docker compose ps
```

## Adresy usług

| Usługa | Adres |
| :--- | :--- |
| **Aplikacja WWW (Frontend React)** | http://localhost:3000 |
| **API Gateway (Health Check)** | http://localhost:8000/health |
| **Swagger — Membership Service** | http://localhost:8001/docs |
| **Swagger — Booking Service** | http://localhost:8002/docs |
| **Swagger — Notification Service** | http://localhost:8003/docs |
| **Panel RabbitMQ** | http://localhost:15672 (`fitpulse_mq` / `fitpulse_mq_pass`) |

## Konta testowe (seed)

* **Klient:** `klient@fitpulse.pl` / `klient123`
* **Trener:** `trener@fitpulse.pl` / `trener123`
* **Pracownik:** `pracownik@fitpulse.pl` / `pracownik123`
* **Admin:** `admin@fitpulse.pl` / `admin123`

## Uruchomienie testów automatycznych (pytest)

```powershell
pip install -r tests/requirements.txt
pytest -v tests/
```
