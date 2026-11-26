import json
import logging

import aio_pika

from app.core.config import settings

logger = logging.getLogger("membership.messaging")


class EventPublisher:
    def __init__(self) -> None:
        self._connection: aio_pika.RobustConnection | None = None
        self._channel: aio_pika.Channel | None = None
        self._exchange: aio_pika.Exchange | None = None

    async def connect(self) -> None:
        try:
            self._connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            self._channel = await self._connection.channel()
            self._exchange = await self._channel.declare_exchange(
                settings.RABBITMQ_EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
            )
            logger.info("Połączono z RabbitMQ (exchange: %s)", settings.RABBITMQ_EXCHANGE)
        except Exception as exc:
            logger.warning("Nie udało się połączyć z RabbitMQ przy starcie: %s", exc)

    async def close(self) -> None:
        if self._connection and not self._connection.is_closed:
            await self._connection.close()

    async def publish(self, routing_key: str, payload: dict) -> None:
        if self._exchange is None:
            await self.connect()
        if self._exchange is None:
            logger.error("Pominięto publikację zdarzenia %s — brak połączenia z RabbitMQ.", routing_key)
            return

        message = aio_pika.Message(
            body=json.dumps(payload, default=str).encode("utf-8"),
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await self._exchange.publish(message, routing_key=routing_key)
        logger.info("Opublikowano zdarzenie '%s': %s", routing_key, payload)


event_publisher = EventPublisher()
