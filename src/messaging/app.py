from typing import Annotated

from fastapi import Depends, Request
from faststream.kafka import KafkaBroker


async def get_kafka_broker(request: Request) -> KafkaBroker:
    return request.app.state.kafka_broker


KafkaBrokerClientDep = Annotated[KafkaBroker, Depends(get_kafka_broker)]
