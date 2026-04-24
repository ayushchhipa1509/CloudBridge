"""
Azure Blob Storage client — connect, discover, list, upload.
"""

import os
from dotenv import load_dotenv
from azure.identity import ClientSecretCredential
from azure.mgmt.storage import StorageManagementClient
from azure.storage.blob import BlobServiceClient

load_dotenv()


def connect_azure(tenant_id, client_id, client_secret, subscription_id):
    """
    Authenticate via Service Principal.
    Returns (credential, mgmt_client).
    Raises on failure.
    """
    credential = ClientSecretCredential(
        tenant_id=tenant_id,
        client_id=client_id,
        client_secret=client_secret,
    )
    mgmt_client = StorageManagementClient(credential, subscription_id)
    # Force a call to validate the credential works
    list(mgmt_client.storage_accounts.list())
    return credential, mgmt_client


def list_storage_accounts(mgmt_client):
    """List all storage accounts in the subscription."""
    return list(mgmt_client.storage_accounts.list())


def get_blob_service_client(credential, account_name):
    """Create a BlobServiceClient for the given storage account."""
    account_url = f"https://{account_name}.blob.core.windows.net"
    return BlobServiceClient(account_url=account_url, credential=credential)


def list_containers(blob_service_client):
    """List all blob containers in the storage account."""
    return list(blob_service_client.list_containers())


def create_container(blob_service_client, container_name):
    """Create a new blob container."""
    blob_service_client.create_container(container_name)
