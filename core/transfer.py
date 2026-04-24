"""
Transfer logic — incremental check + single-object transfer.
"""

import io
from datetime import datetime
from azure.core.exceptions import ResourceNotFoundError


def blob_exists_with_etag(container_client, blob_name, oci_etag):
    """
    Check if a blob already exists in Azure with a matching OCI etag.
    Returns True if the blob is up-to-date (skip transfer).
    """
    try:
        blob_client = container_client.get_blob_client(blob_name)
        props = blob_client.get_blob_properties()
        return props.metadata.get("oci_etag", "") == oci_etag
    except ResourceNotFoundError:
        return False


def transfer_single_object(
    oci_client, container_client, namespace, bucket_name, obj, delete_after=False
):
    """
    Transfer one object: OCI → Azure.

    Returns (status, message, size_bytes) where status is one of:
        'transferred', 'skipped', 'failed'
    """
    object_name = obj.name
    oci_etag = obj.etag if hasattr(obj, "etag") else ""

    # ── Incremental check ────────────────────────────────────
    if blob_exists_with_etag(container_client, object_name, oci_etag):
        return "skipped", f"Already up-to-date: {object_name}", 0

    # ── Download from OCI ────────────────────────────────────
    try:
        response = oci_client.get_object(
            namespace_name=namespace,
            bucket_name=bucket_name,
            object_name=object_name,
        )
        file_data = response.data.content
    except Exception as e:
        return "failed", f"Download error: {object_name} — {e}", 0

    # ── Upload to Azure ──────────────────────────────────────
    try:
        blob_client = container_client.get_blob_client(object_name)
        blob_client.upload_blob(
            data=io.BytesIO(file_data),
            overwrite=True,
            metadata={
                "oci_etag": oci_etag,
                "transferred_at": datetime.utcnow().isoformat(),
            },
        )
        size_bytes = len(file_data)
        size_kb = size_bytes / 1024
        msg = f"Uploaded: {object_name} ({size_kb:.1f} KB)"
    except Exception as e:
        return "failed", f"Upload error: {object_name} — {e}", 0

    # ── Optional: delete from source ─────────────────────────
    if delete_after:
        try:
            oci_client.delete_object(
                namespace_name=namespace,
                bucket_name=bucket_name,
                object_name=object_name,
            )
            msg += " | Deleted from OCI"
        except Exception as e:
            msg += f" | Delete warning: {e}"

    return "transferred", msg, size_bytes
