import logging
import os

from azure.storage.blob import BlobServiceClient

try:
    from .config import (AZURE_STORAGE_CONNECTION_STRING, AZURE_CONTAINER_NAME)
except ImportError:
    from config import (AZURE_STORAGE_CONNECTION_STRING, AZURE_CONTAINER_NAME)

logger = logging.getLogger("azure_blob_upload_api.blob_service")
blob_service_client = BlobServiceClient.from_connection_string(AZURE_STORAGE_CONNECTION_STRING)

def upload_blob(file_path: str):
    """
    Upload a local file to Azure Blob Storage.
    """

    blob_name = file_path.split("\\")[-1].split("/")[-1]
    logger.info("Uploading local file %s to Azure Blob Storage", blob_name)

    blob_client = blob_service_client.get_blob_client(
        container=AZURE_CONTAINER_NAME,
        blob=f"cars/{blob_name}"
    )

    with open(file_path, "rb") as data:
        blob_client.upload_blob(data, overwrite=True)

    logger.info("Upload successful for local file %s", blob_name)
    print("Upload Successful!")
    print("Blob URL:", blob_client.url)

def upload_blob_from_stream(file_name: str, data):
    """
    Upload file-like data to Azure Blob Storage.
    """

    blob_name = file_name.strip().lstrip("/")
    logger.info("Uploading stream file %s to Azure Blob Storage", blob_name)

    blob_client = blob_service_client.get_blob_client(
        container=AZURE_CONTAINER_NAME,
        blob=f"cars/{blob_name}"
    )
    data.seek(0)
    blob_client.upload_blob(data, overwrite=True)

    blob_url = blob_client.url
    logger.info("Upload successful for stream file %s url=%s", blob_name, blob_url)
    return blob_url


def list_user_blobs(username: str):
    """
    List blobs for a specific user folder.
    """

    username = username.strip().lower()
    prefix = f"cars/{username}/"
    container_client = blob_service_client.get_container_client(AZURE_CONTAINER_NAME)
    blobs = container_client.list_blobs(name_starts_with=prefix)

    results = []
    for blob in blobs:
        results.append(
            {
                "name": blob.name[len(prefix):],
                "url": container_client.get_blob_client(blob.name).url,
            }
        )
    return results
