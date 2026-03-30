"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: conftest.py
Description: Shared pytest fixtures used across the test suite.
"""

# import standard library
import dataclasses
from unittest.mock import Mock

# import third-party libraries
import pytest

# import project modules
from config import Config


@pytest.fixture
def sample_pipeline_runs():
    """List of pipeline run dicts with a mix of Succeeded, Failed, and InProgress."""
    return [
        {
            "pipeline_name": "Pipeline1",
            "status": "Succeeded",
            "trigger_name": "Schedule",
            "trigger_type": "Schedule",
            "start_time": "2026-03-21 10:00:00",
            "end_time": "2026-03-21 10:15:00",
            "duration_seconds": "0h 15m 0s",
            "run_id": "run1",
        },
        {
            "pipeline_name": "Pipeline2",
            "status": "Failed",
            "trigger_name": "Manual",
            "trigger_type": "Manual",
            "start_time": "2026-03-21 11:00:00",
            "end_time": "2026-03-21 11:30:00",
            "duration_seconds": "0h 30m 0s",
            "run_id": "run2",
        },
        {
            "pipeline_name": "Pipeline3",
            "status": "InProgress",
            "trigger_name": "Schedule",
            "trigger_type": "Schedule",
            "start_time": "2026-03-21 12:00:00",
            "end_time": None,
            "duration_seconds": None,
            "run_id": "run3",
        },
    ]


@pytest.fixture
def base_config():
    """Complete Config object with safe test values (production mode, blob enabled)."""
    return Config(
        synapse_endpoint="https://test.dev.azuresynapse.net",
        acs_endpoint="https://test.communication.azure.com",
        sender_address="noreply@test.azurecomm.net",
        recipient_list=["user@example.com"],
        managed_identity_client_id=None,
        hours_back=24,
        blob_storage_account_url="https://teststorage.blob.core.windows.net",
        blob_container_name="reports",
        blob_folder_path="dailysnapshots",
        is_local_env=False,
    )


@pytest.fixture
def local_config(base_config):
    """Config variant for local environment (writes to filesystem, not blob)."""
    return dataclasses.replace(base_config, is_local_env=True, blob_storage_account_url=None)


@pytest.fixture
def mock_credential():
    """Mock Azure TokenCredential."""
    return Mock()
