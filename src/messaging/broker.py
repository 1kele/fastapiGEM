from faststream.kafka import KafkaBroker

from src.config import setting

broker = KafkaBroker(
    setting.KAFKA_BOOTSTRAP_SERVERS,
    allow_auto_create_topics=True,
    acks="all",
    enable_idempotence=True,
    request_timeout_ms=10_000,
    graceful_timeout=10.0,
)
