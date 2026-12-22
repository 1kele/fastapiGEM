import asyncio
from datetime import UTC, datetime

from aiokafka.errors import KafkaError  # type: ignore[import-untyped]
from faststream.kafka import KafkaBroker
from loguru import logger

from src.database import async_session_maker
from src.repositories.outbox_event import OutBoxEventRepository


async def publish_pending_events(broker: KafkaBroker) -> None:
    async with async_session_maker() as session:
        outbox = OutBoxEventRepository(session)
        events = await outbox.get_events()

        for event in events:
            try:
                async with asyncio.timeout(10):
                    await broker.publish(topic=event.topic, message=event.payload)
            except KafkaError, TimeoutError:
                logger.exception("Failed to publish outbox event: id={}", event.id)
                continue

            event.published_at = datetime.now(UTC)
        await session.commit()
