from faststream import FastStream

from src.messaging.broker import broker
from src.messaging.consumers.email_send import router

broker.include_router(router)

app = FastStream(broker)
