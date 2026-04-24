"""
OCI Object Storage client — connect, discover, list, download.
"""

import os
import oci
from dotenv import load_dotenv

load_dotenv()

# Common OCI regions for the dropdown
OCI_REGIONS = [
    "ap-mumbai-1",
    "ap-hyderabad-1",
    "ap-melbourne-1",
    "ap-osaka-1",
    "ap-seoul-1",
    "ap-sydney-1",
    "ap-tokyo-1",
    "ca-montreal-1",
    "ca-toronto-1",
    "eu-amsterdam-1",
    "eu-frankfurt-1",
    "eu-zurich-1",
    "me-jeddah-1",
    "sa-saopaulo-1",
    "uk-london-1",
    "us-ashburn-1",
    "us-phoenix-1",
]


def build_oci_config(tenancy, user, fingerprint, region, key_file=None, key_content=None):
    """Build an OCI config dict from individual values."""
    config = {
        "tenancy":     tenancy,
        "user":        user,
        "fingerprint": fingerprint,
        "region":      region,
    }
    if key_content:
        config["key_content"] = key_content
    elif key_file:
        config["key_file"] = key_file
    return config


def connect_oci(config):
    """
    Validate config, create ObjectStorageClient, discover namespace.
    Returns (client, namespace).
    Raises on failure.
    """
    oci.config.validate_config(config)
    client = oci.object_storage.ObjectStorageClient(config)
    namespace = client.get_namespace().data
    return client, namespace


def list_buckets(client, namespace, compartment_id):
    """List all buckets in the given compartment."""
    response = client.list_buckets(
        namespace_name=namespace,
        compartment_id=compartment_id,
    )
    return response.data


def list_objects(client, namespace, bucket_name):
    """
    Paginate through all objects in an OCI bucket.
    Returns list of ObjectSummary (name, size, etag, time_created, etc.).
    """
    objects = []
    next_start = None

    while True:
        kwargs = {
            "namespace_name": namespace,
            "bucket_name":    bucket_name,
            "fields":         "name,size,etag,timeCreated,timeModified",
        }
        if next_start:
            kwargs["start"] = next_start

        response = client.list_objects(**kwargs)
        objects.extend(response.data.objects)

        if response.data.next_start_with:
            next_start = response.data.next_start_with
        else:
            break

    return objects


def download_object(client, namespace, bucket_name, object_name):
    """Download a single object's content. Returns bytes."""
    response = client.get_object(
        namespace_name=namespace,
        bucket_name=bucket_name,
        object_name=object_name,
    )
    return response.data.content


def delete_object(client, namespace, bucket_name, object_name):
    """Delete a single object from OCI."""
    client.delete_object(
        namespace_name=namespace,
        bucket_name=bucket_name,
        object_name=object_name,
    )
