import asyncio
import json
import logging

import aio_pika

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.notification import Notification

logger = logging.getLogger("notification.consumer")


def format_message(event_type: str, data: dict) -> str:
    if event_type == "membership.purchased":
        return (
            f"Aktywowano karnet '{data.get('nazwa_karnetu')}' "
            f"(cena: {data.get('cena')} PLN), ważny do {data.get('data_waznosci')}."
        )
    if event_type == "booking.created":
        return (
            f"Potwierdzono rezerwację #{data.get('id_rezerwacji')} na zajęcia "
            f"'{data.get('nazwa_zajec')}' w klubie {data.get('nazwa_silowni')} "
            f"({data.get('data_rozpoczecia')})."
        )
    if event_type == "booking.cancelled":
        return (
            f"Anulowano rezerwację #{data.get('id_rezerwacji')} na zajęcia "
            f"'{data.get('nazwa_zajec')}' w klubie {data.get('nazwa_silowni')}."
        )
    return f"Zdarzenie systemowe '{event_type}': {json.dumps(data, ensure_ascii=False)}"


class EventConsumer:
    def __init__(self) -> None:
        self._connection: aio_pika.RobustConnection | None = None
        self._task: asyncio.Task | None = None

    async def _handle_message(self, message: aio_pika.IncomingMessage) -> None:
        # Context manager zapewnia manual ACK po sukcesie lub NACK -> DLQ przy błędzie
        async with message.process(requeue=False):
            payload = json.loads(message.body.decode("utf-8"))
            event_type = payload.get("event_type") or message.routing_key or "unknown"
            user_id = int(payload.get("id_uzytkownika", 0))
            content = format_message(event_type, payload)

            async with AsyncSessionLocal() as db:
                notif = Notification(
                    id_uzytkownika=user_id,
                    typ_zdarzenia=event_type,
                    tresc=content,
                    status="WYSLANE",
                )
                db.add(notif)
                await db.commit()

            logger.info("Zapisano powiadomienie [%s] dla użytkownika #%s: %s", event_type, user_id, content)

    async def _consume_loop(self) -> None:
        while True:
            try:
                self._connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
                channel = await self._connection.channel()
                await channel.set_qos(prefetch_count=10)

                # Deklaracja Dead Letter Exchange i Dead Letter Queue (RYZ-03)
                dlx = await channel.declare_exchange(
                    settings.RABBITMQ_DLX, aio_pika.ExchangeType.DIRECT, durable=True
                )
                dlq = await channel.declare_queue(settings.RABBITMQ_DLQ, durable=True)
                await dlq.bind(dlx, routing_key=settings.RABBITMQ_DLQ)

                # Główna wymiana zdarzeń (Topic Exchange) i trwała kolejka powiadomień
                exchange = await channel.declare_exchange(
                    settings.RABBITMQ_EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
                )
                queue = await channel.declare_queue(
                    settings.RABBITMQ_QUEUE,
                    durable=True,
                    arguments={
                        "x-dead-letter-exchange": settings.RABBITMQ_DLX,
                        "x-dead-letter-routing-key": settings.RABBITMQ_DLQ,
                    },
                )
                await queue.bind(exchange, routing_key="membership.*")
                await queue.bind(exchange, routing_key="booking.*")

                logger.info(
                    "Nasłuchiwanie zdarzeń RabbitMQ na kolejce '%s' (DLQ: '%s')",
                    settings.RABBITMQ_QUEUE,
                    settings.RABBITMQ_DLQ,
                )
                await queue.consume(self._handle_message)
                await asyncio.Future()  # Utrzymuj pętlę aktywną
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning("Błąd konsumenta RabbitMQ: %s. Ponawiam za 5s...", exc)
                await asyncio.sleep(5)

    def start(self) -> None:
        self._task = asyncio.create_task(self._consume_loop())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        if self._connection and not self._connection.is_closed:
            await self._connection.close()


event_consumer = EventConsumer()
