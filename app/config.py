import os
from dotenv import load_dotenv

load_dotenv()

AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
AZURE_CONTAINER_NAME = os.getenv("AZURE_CONTAINER_NAME")
AZURE_QUEUE_NAME = os.getenv("AZURE_QUEUE_NAME", "saturn")
API_KEY = os.getenv("API_KEY", "change-me")
