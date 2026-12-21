from src.messaging.broker import broker
from src.messaging.schemas import MagicLinkRequestedEvent, RequestCreatedEvent
from src.messaging.topics import KafkaTopic
from src.utils.email_sender import send_email


@broker.subscriber(KafkaTopic.REQUEST_CREATED.value)
async def handle_request_create(message: RequestCreatedEvent):
    await send_email(
        email_to=message.email,
        subject="Request created",
        body=f"You have created a new request #{message.request_id}",
    )


@broker.subscriber(KafkaTopic.MAGIC_LINK_SEND.value)
async def handle_magic_link_requested(message: MagicLinkRequestedEvent):
    await send_email(
        email_to=message.email,
        subject="Sign in to Gem Scout",
        body=f"Click here to sign in: {message.link}",
    )
