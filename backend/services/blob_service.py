"""Azure Blob Storage service. Falls back to local storage in dev mode."""
import os
from pathlib import Path

_use_azure = bool(os.environ.get("AZURE_STORAGE_CONNECTION_STRING"))

if _use_azure:
    from azure.storage.blob import BlobServiceClient

LOCAL_STORAGE = Path(__file__).parent.parent.parent / "uploads"
LOCAL_STORAGE.mkdir(exist_ok=True)


def upload_binary(file_bytes: bytes, filename: str, container: str = None) -> str:
    """Upload binary to Azure Blob (or local fallback). Returns URL/path."""
    if _use_azure:
        conn_str = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
        container = container or os.environ.get("AZURE_BLOB_CONTAINER", "binaries")
        client = BlobServiceClient.from_connection_string(conn_str)
        blob_client = client.get_blob_client(container=container, blob=filename)
        blob_client.upload_blob(file_bytes, overwrite=True)
        return blob_client.url
    else:
        local_path = LOCAL_STORAGE / filename
        local_path.write_bytes(file_bytes)
        return f"/uploads/{filename}"


def download_binary(blob_url_or_path: str) -> bytes:
    """Download binary from Azure Blob or local path."""
    if blob_url_or_path.startswith("https://"):
        # Extract blob name from URL and use connection string for auth.
        # Example URL: https://acct.blob.core.windows.net/container/blob_name
        from urllib.parse import urlparse
        parsed = urlparse(blob_url_or_path)
        # path = "/container/blob_name"
        parts = parsed.path.lstrip("/").split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Cannot parse blob URL: {blob_url_or_path}")
        container, blob_name = parts

        conn_str = os.environ.get("AZURE_STORAGE_CONNECTION_STRING", "")
        if not conn_str:
            raise RuntimeError("AZURE_STORAGE_CONNECTION_STRING not set")
        client = BlobServiceClient.from_connection_string(conn_str)
        blob_client = client.get_blob_client(container=container, blob=blob_name)
        return blob_client.download_blob().readall()
    else:
        filename = blob_url_or_path.split("/")[-1]
        return (LOCAL_STORAGE / filename).read_bytes()
