from faststream import AckPolicy
from faststream.kafka import KafkaRouter
from loguru import logger

from src.messaging.schemas import MagicLinkRequestedEvent, RequestCreatedEvent
from src.messaging.topics import KafkaTopic
from src.utils.email_sender import send_email

router = KafkaRouter()


@router.subscriber(
    KafkaTopic.REQUEST_CREATED.value,
    group_id="request-notifications",
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def handle_request_create(message: RequestCreatedEvent):
    try:
        await send_email(
            email_to=message.email,
            subject="Request created",
            body=f"You have created a new request #{message.request_id}",
        )
    except Exception:
        logger.exception("Failed to send email")
        raise


@router.subscriber(
    KafkaTopic.MAGIC_LINK_SEND.value,
    group_id="magic-link-notifications",
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def handle_magic_link_requested(message: MagicLinkRequestedEvent):
    try:
        await send_email(
            email_to=message.email,
            subject="Sign in to Gem Scout",
            body=f"Click here to sign in: {message.link}",
        )
    except Exception:
        logger.exception("Failed to send email")
        raise
