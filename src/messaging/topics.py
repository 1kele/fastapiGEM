from enum import Enum


class KafkaTopic(str, Enum):
    REQUEST_CREATED = "request.created"
    MAGIC_LINK_SEND = "magic_link.send"
