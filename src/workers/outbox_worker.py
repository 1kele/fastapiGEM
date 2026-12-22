import asyncio

from src.messaging.broker import broker
from src.messaging.outbox_publisher import publish_pending_events


async def main():
    await broker.start()
    try:
        while True:
            await publish_pending_events(broker)
            await asyncio.sleep(1)
    finally:
        await broker.stop()


if __name__ == "__main__":
    asyncio.run(main())
