import base64
import logging
from datetime import timedelta

from azure.core.exceptions import ResourceExistsError
from azure.storage.queue import QueueServiceClient

try:
    from .config import (AZURE_QUEUE_NAME, AZURE_STORAGE_CONNECTION_STRING)
except ImportError:
    from config import (AZURE_QUEUE_NAME, AZURE_STORAGE_CONNECTION_STRING)

logger = logging.getLogger("azure_blob_upload_api.queue_service")
queue_service_client = QueueServiceClient.from_connection_string(AZURE_STORAGE_CONNECTION_STRING)


def _create_queue_if_missing(queue_client):
    try:
        queue_client.create_queue()
    except ResourceExistsError:
        logger.debug("Azure queue '%s' already exists.", AZURE_QUEUE_NAME)


def _expiry_seconds(amount: int, unit: str) -> int:
    unit = unit.lower()
    if unit == "seconds":
        return amount
    if unit == "minutes":
        return int(timedelta(minutes=amount).total_seconds())
    if unit == "hours":
        return int(timedelta(hours=amount).total_seconds())
    if unit == "days":
        return int(timedelta(days=amount).total_seconds())
    raise ValueError("Expiry unit must be seconds, minutes, hours, or days.")


def send_queue_message(message: str, expiry_amount: int = 1, expiry_unit: str = "hours", keep_base64: bool = True):
    """Send a message to the configured Azure Storage queue."""

    if not message or not message.strip():
        raise ValueError("Queue message must not be empty.")

    if not 1 <= expiry_amount <= 7:
        raise ValueError("Expiry amount must be between 1 and 7.")

    if expiry_unit.lower() not in {"seconds", "minutes", "hours", "days"}:
        raise ValueError("Expiry unit must be seconds, minutes, hours, or days.")

    queue_client = queue_service_client.get_queue_client(AZURE_QUEUE_NAME)
    _create_queue_if_missing(queue_client)

    content = message.strip()
    if keep_base64:
        content = base64.b64encode(content.encode("utf-8")).decode("ascii")

    ttl = _expiry_seconds(expiry_amount, expiry_unit)
    logger.info("Sending message to queue %s with ttl=%s seconds", AZURE_QUEUE_NAME, ttl)

    result = queue_client.send_message(content, time_to_live=ttl)
    return {
        "message_id": getattr(result, "id", None),
        "pop_receipt": getattr(result, "pop_receipt", None),
        "expiry_seconds": ttl,
        "stored_as_base64": keep_base64,
    }
