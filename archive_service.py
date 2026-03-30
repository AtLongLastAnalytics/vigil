"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: archive_service.py
Description: Handles archiving of pipeline run data to local file system or
    Azure Blob Storage depending on deployment environment.
"""

# import standard library
import csv
import io
import logging
import os
from datetime import datetime, timezone

# import third-party libraries
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobClient
from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

# import project modules
from config import Config

# initialize logger
logger = logging.getLogger(__name__)


def archive_runs(
    runs: list[dict], config: Config, credential: DefaultAzureCredential, now_utc: datetime
) -> None:
    """
    Archive pipeline run data to local file or blob storage.

    Routes to local file system in local mode (Development environment),
    otherwise always uploads to Azure Blob Storage in production mode.

    Args:
        runs (list[dict]): list of pipeline run dictionaries
        config (Config): configuration object with blob settings and environment flag
        credential (DefaultAzureCredential): Azure credential for blob authentication
        now_utc (datetime): current datetime in the configured timezone
    """
    date_str = now_utc.strftime("%Y-%m-%d")
    filename = f"pipeline_runs_{date_str}.csv"

    if config.is_local_env:
        _save_to_local(runs, filename, now_utc)
    else:
        if not config.blob_storage_account_url:
            raise ValueError(
                "BLOB_STORAGE_ACCOUNT_URL is required in production mode because archiving is mandatory"
            )
        _upload_to_blob(runs, filename, config, credential)


def _save_to_local(runs: list[dict], filename: str, now_utc: datetime) -> None:
    """
    Save pipeline run data to local file system.

    Creates `data/` directory if it doesn't exist and writes CSV file.

    Args:
        runs (list[dict]): list of pipeline run dictionaries
        filename (str): name of the CSV file (e.g., "pipeline_runs_2024-03-21.csv")
        now_utc (datetime): current datetime (used for logging)
    """
    data_dir = "data"
    os.makedirs(data_dir, exist_ok=True)
    filepath = os.path.join(data_dir, filename)

    try:
        if runs:
            fieldnames = list(runs[0].keys())
            with open(filepath, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(runs)
        logger.info(f"Archived pipeline runs to: {os.path.abspath(filepath)}")
    except Exception as e:
        logger.error(f"Failed to save archive to local file: {e}", exc_info=True)
        raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def _upload_to_blob(
    runs: list[dict], filename: str, config: Config, credential: DefaultAzureCredential
) -> None:
    """
    Upload pipeline run data as CSV to Azure Blob Storage.

    With retry logic: 3 attempts with exponential backoff (2s → 4s → 30s max).

    Args:
        runs (list[dict]): list of pipeline run dictionaries
        filename (str): name of the CSV file (e.g., "pipeline_runs_2024-03-21.csv")
        config (Config): configuration object with blob settings
        credential (DefaultAzureCredential): Azure credential for authentication

    Raises:
        Exception: if upload fails after all retry attempts
    """
    # convert runs to CSV bytes
    csv_buffer = io.StringIO()
    if runs:
        writer = csv.DictWriter(csv_buffer, fieldnames=list(runs[0].keys()))
        writer.writeheader()
        writer.writerows(runs)
    csv_data = csv_buffer.getvalue().encode("utf-8")

    # construct blob path
    blob_path = f"{config.blob_folder_path}/{filename}"

    logger.debug(f"Uploading to blob: {config.blob_container_name}/{blob_path}")

    # create blob client and upload
    blob_client = BlobClient(
        account_url=config.blob_storage_account_url,
        container_name=config.blob_container_name,
        blob_name=blob_path,
        credential=credential,
    )

    if blob_client.exists():
        logger.warning(
            f"Overwriting existing blob archive: {config.blob_container_name}/{blob_path} "
            f"(UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}). "
            "This may indicate a duplicate trigger or manual re-run."
        )

    blob_client.upload_blob(csv_data, overwrite=True)
    logger.info(
        f"Archived pipeline runs to blob: {config.blob_container_name}/{blob_path}",
        extra={"custom_dimensions": {"blob_path": blob_path, "row_count": len(runs)}},
    )

