import logging
import os
from asyncio import to_thread

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import uvicorn
from pydantic import BaseModel

try:
    from .blob_service import upload_blob_from_stream
    from .config import API_KEY
    from .queue_service import send_queue_message
except ImportError:
    from blob_service import upload_blob_from_stream
    from config import API_KEY
    from queue_service import send_queue_message


class QueuePayload(BaseModel):
    message: str
    expiry_amount: int = 1
    expiry_unit: str = "hours"
    keep_base64: bool = True

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger("azure_blob_upload_api")
security = HTTPBearer(auto_error=False)

app = FastAPI(
    title="Azure Blob Upload API",
    description="Upload any document to Azure Blob Storage using FastAPI.",
    version="1.0.0",
)


@app.on_event("startup")
def startup_event():
    logger.info("Azure Blob Upload API starting")


@app.get("/")
def root():
    logger.info("Root endpoint called")
    return {"message": "Send a POST request to /upload with key 'file' and any document."}


def validate_api_key(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        logger.warning("Unauthorized request without bearer token")
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Bearer token required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if credentials.credentials != API_KEY:
        logger.warning("Unauthorized request with invalid API key")
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Invalid API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return credentials.credentials


@app.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    api_key: str = Depends(validate_api_key),
):
    if not file.filename:
        logger.error("Upload failed: empty filename")
        raise HTTPException(status_code=400, detail="No file uploaded.")

    blob_name = os.path.basename(file.filename)
    logger.info("Received upload request for file=%s content_type=%s", blob_name, file.content_type)

    try:
        blob_url = await to_thread(upload_blob_from_stream, blob_name, file.file)
    except Exception as exc:
        logger.exception("Upload failed for file=%s", blob_name)
        raise HTTPException(status_code=500, detail="Upload failed.") from exc

    logger.info("Upload successful for file=%s url=%s", blob_name, blob_url)
    return JSONResponse(
        status_code=200,
        content={
            "filename": blob_name,
            "content_type": file.content_type,
            "blob_url": blob_url,
            "message": "Upload successful.",
        },
    )


@app.post("/queue/send")
async def enqueue_message(
    payload: QueuePayload,
    api_key: str = Depends(validate_api_key),
):
    if payload.expiry_amount < 1 or payload.expiry_amount > 7:
        raise HTTPException(status_code=400, detail="Expiry amount must be between 1 and 7.")

    try:
        result = await to_thread(
            send_queue_message,
            payload.message,
            payload.expiry_amount,
            payload.expiry_unit,
            payload.keep_base64,
        )
    except ValueError as exc:
        logger.warning("Queue payload validation failed: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Queue send failed")
        raise HTTPException(status_code=500, detail="Failed to enqueue message.") from exc

    return JSONResponse(
        status_code=200,
        content={
            "queue_name": os.getenv("AZURE_QUEUE_NAME", "saturn"),
            "message_id": result["message_id"],
            "expiry_seconds": result["expiry_seconds"],
            "stored_as_base64": result["stored_as_base64"],
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)