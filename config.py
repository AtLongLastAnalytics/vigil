"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: config.py
Description: Configuration dataclass and loader that reads and validates environment
    variables for the function app.
"""

# import standard library
import logging
import os
from dataclasses import dataclass

# initialize logger
logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Configuration for Vigil."""

    synapse_endpoint: str
    acs_endpoint: str
    sender_address: str
    recipient_list: list[str]
    managed_identity_client_id: str | None
    hours_back: int
    blob_storage_account_url: str | None
    blob_container_name: str
    blob_folder_path: str
    is_local_env: bool


def load_config() -> Config:
    """
    Load and validate configuration from environment variables.

    Returns:
        Config: populated configuration object with all validated settings

    Raises:
        ValueError: if required environment variables are missing or invalid
    """
    # required environment variables
    try:
        synapse_endpoint = os.environ["SYNAPSE_ENDPOINT"]
        acs_endpoint = os.environ["ACS_ENDPOINT"]
        sender_address = os.environ["SENDER_ADDRESS"]
        recipient_addresses_str = os.environ["RECIPIENT_ADDRESSES"]
    except KeyError as e:
        raise ValueError(
            f"Missing required environment variable: {e.args[0]}. "
            "Please check your local.settings.json or Azure Function app settings."
        ) from e

    # validate and parse recipient addresses
    if not recipient_addresses_str.strip():
        raise ValueError("RECIPIENT_ADDRESSES cannot be empty")

    recipient_list = [
        addr.strip()
        for addr in recipient_addresses_str.split(",")
        if addr.strip()
    ]
    if not recipient_list:
        raise ValueError(
            "No valid email addresses in RECIPIENT_ADDRESSES after parsing"
        )

    # optional environment variables with defaults
    managed_identity_client_id = os.environ.get("MANAGED_IDENTITY_CLIENT_ID")

    try:
        hours_back = int(os.environ.get("HOURS_BACK", "24"))
    except ValueError:
        raise ValueError("HOURS_BACK must be an integer")

    if hours_back < 1 or hours_back > 720:
        raise ValueError("HOURS_BACK must be between 1 and 720 (30 days)")

    # blob storage configuration: optional in local mode, required in production
    blob_storage_account_url = os.environ.get("BLOB_STORAGE_ACCOUNT_URL")
    blob_container_name = os.environ.get("BLOB_CONTAINER_NAME", "reports")
    blob_folder_path = os.environ.get("BLOB_FOLDER_PATH", "dailysnapshots")

    if blob_storage_account_url is not None:
        blob_storage_account_url = blob_storage_account_url.strip() or None
    blob_container_name = blob_container_name.strip()
    blob_folder_path = blob_folder_path.strip()

    if not blob_container_name:
        raise ValueError("BLOB_CONTAINER_NAME cannot be empty")

    if not blob_folder_path:
        raise ValueError("BLOB_FOLDER_PATH cannot be empty")

    if ".." in blob_folder_path.replace("\\", "/").split("/"):
        raise ValueError(
            f"BLOB_FOLDER_PATH '{blob_folder_path}' contains invalid path traversal sequences"
        )
    # environment detection: set AZURE_FUNCTIONS_ENVIRONMENT=Development locally
    # in Azure, the Functions host sets this to "Production" automatically
    is_local_env = (
        os.environ.get("AZURE_FUNCTIONS_ENVIRONMENT", "Production") == "Development"
    )

    if not is_local_env and not blob_storage_account_url:
        raise ValueError(
            "BLOB_STORAGE_ACCOUNT_URL is required in production mode because archiving is mandatory"
        )

    if is_local_env:
        logger.info(
            "Running in local mode — archiving to local filesystem "
            "(AZURE_FUNCTIONS_ENVIRONMENT=Development)"
        )
    else:
        archive_target = (
            f"blob storage ({blob_storage_account_url}) / {blob_container_name}/{blob_folder_path}"
        )
        logger.info(f"Running in production mode — archiving to {archive_target}")

    logger.info(
        f"Configuration loaded: synapse_endpoint={synapse_endpoint}, "
        f"recipients={len(recipient_list)}, hours_back={hours_back}, "
        f"archive={'local' if is_local_env else 'blob'}"
    )

    return Config(
        synapse_endpoint=synapse_endpoint,
        acs_endpoint=acs_endpoint,
        sender_address=sender_address,
        recipient_list=recipient_list,
        managed_identity_client_id=managed_identity_client_id,
        hours_back=hours_back,
        blob_storage_account_url=blob_storage_account_url,
        blob_container_name=blob_container_name,
        blob_folder_path=blob_folder_path,
        is_local_env=is_local_env,
    )

