"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: test_config.py
Description: Test suite for the config module; covers env var loading, validation,
    and defaults.
"""

# import third-party libraries
import pytest

# import project modules
from config import load_config

TEST_ACS_ENDPOINT = "https://test.communication.azure.com"


@pytest.fixture(autouse=True)
def _default_to_local_env(monkeypatch):
    """Default tests to local mode unless a test explicitly overrides it."""
    monkeypatch.setenv("AZURE_FUNCTIONS_ENVIRONMENT", "Development")


class TestLoadConfig:
    """Test configuration loading."""

    def test_load_config_with_valid_env_vars(self, monkeypatch):
        """Test successful config load with valid environment variables."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user1@example.com,user2@example.com")

        config = load_config()

        assert config.synapse_endpoint == "https://test.dev.azuresynapse.net"
        assert config.acs_endpoint == "https://test.communication.azure.com"
        assert config.sender_address == "noreply@test.azurecomm.net"
        assert config.recipient_list == ["user1@example.com", "user2@example.com"]

    def test_missing_required_env_var(self, monkeypatch):
        """Test error when required environment variable is missing."""
        # remove all required env vars
        for var in ["SYNAPSE_ENDPOINT", "ACS_ENDPOINT", "SENDER_ADDRESS", "RECIPIENT_ADDRESSES"]:
            monkeypatch.delenv(var, raising=False)

        with pytest.raises(ValueError, match="Missing required environment variable"):
            load_config()

    def test_empty_recipient_addresses(self, monkeypatch):
        """Test error when RECIPIENT_ADDRESSES is empty."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "")

        with pytest.raises(ValueError, match="cannot be empty"):
            load_config()

    def test_recipient_addresses_with_spaces(self, monkeypatch):
        """Test that recipient addresses are trimmed of whitespace."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "  user1@example.com  ,  user2@example.com  ")

        config = load_config()

        assert config.recipient_list == ["user1@example.com", "user2@example.com"]

    def test_recipient_addresses_all_empty_after_parsing(self, monkeypatch):
        """Test error when RECIPIENT_ADDRESSES has only commas/whitespace."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", " , , ")

        with pytest.raises(ValueError, match="No valid email addresses"):
            load_config()

    def test_optional_managed_identity_client_id(self, monkeypatch):
        """Test that MANAGED_IDENTITY_CLIENT_ID is optional."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.delenv("MANAGED_IDENTITY_CLIENT_ID", raising=False)

        config = load_config()

        assert config.managed_identity_client_id is None

    def test_hours_back_default(self, monkeypatch):
        """Test that HOURS_BACK defaults to 24."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.delenv("HOURS_BACK", raising=False)

        config = load_config()

        assert config.hours_back == 24

    def test_hours_back_custom_value(self, monkeypatch):
        """Test that HOURS_BACK can be customized."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("HOURS_BACK", "48")

        config = load_config()

        assert config.hours_back == 48

    def test_hours_back_invalid_value(self, monkeypatch):
        """Test error when HOURS_BACK is not an integer."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("HOURS_BACK", "invalid")

        with pytest.raises(ValueError, match="must be an integer"):
            load_config()

    def test_hours_back_zero_raises(self, monkeypatch):
        """Test error when HOURS_BACK is 0 (below minimum)."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("HOURS_BACK", "0")

        with pytest.raises(ValueError, match="between 1 and 720"):
            load_config()

    def test_hours_back_negative_raises(self, monkeypatch):
        """Test error when HOURS_BACK is negative."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("HOURS_BACK", "-5")

        with pytest.raises(ValueError, match="between 1 and 720"):
            load_config()

    def test_hours_back_exceeds_maximum_raises(self, monkeypatch):
        """Test error when HOURS_BACK exceeds 720 (30 days)."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("HOURS_BACK", "721")

        with pytest.raises(ValueError, match="between 1 and 720"):
            load_config()

    def test_blob_folder_path_traversal_raises(self, monkeypatch):
        """Test error when BLOB_FOLDER_PATH contains path traversal sequences."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("BLOB_FOLDER_PATH", "../../secrets")

        with pytest.raises(ValueError, match="path traversal"):
            load_config()

    def test_blob_folder_path_valid(self, monkeypatch):
        """Test that a normal BLOB_FOLDER_PATH is accepted."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("BLOB_FOLDER_PATH", "reports/daily")

        config = load_config()

        assert config.blob_folder_path == "reports/daily"

    def test_blob_container_name_empty_raises(self, monkeypatch):
        """Test error when BLOB_CONTAINER_NAME is empty/whitespace."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("BLOB_CONTAINER_NAME", "   ")

        with pytest.raises(ValueError, match="BLOB_CONTAINER_NAME cannot be empty"):
            load_config()

    def test_blob_folder_path_empty_raises(self, monkeypatch):
        """Test error when BLOB_FOLDER_PATH is empty/whitespace."""
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("BLOB_FOLDER_PATH", "   ")

        with pytest.raises(ValueError, match="BLOB_FOLDER_PATH cannot be empty"):
            load_config()

    def test_production_requires_blob_storage_account_url(self, monkeypatch):
        """Production mode must fail fast when BLOB_STORAGE_ACCOUNT_URL is missing."""
        monkeypatch.setenv("AZURE_FUNCTIONS_ENVIRONMENT", "Production")
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.delenv("BLOB_STORAGE_ACCOUNT_URL", raising=False)

        with pytest.raises(ValueError, match="BLOB_STORAGE_ACCOUNT_URL is required in production mode"):
            load_config()

    def test_production_with_blob_settings_passes(self, monkeypatch):
        """Production mode should load when all archive settings are present."""
        monkeypatch.setenv("AZURE_FUNCTIONS_ENVIRONMENT", "Production")
        monkeypatch.setenv("SYNAPSE_ENDPOINT", "https://test.dev.azuresynapse.net")
        monkeypatch.setenv("ACS_ENDPOINT", TEST_ACS_ENDPOINT)
        monkeypatch.setenv("SENDER_ADDRESS", "noreply@test.azurecomm.net")
        monkeypatch.setenv("RECIPIENT_ADDRESSES", "user@example.com")
        monkeypatch.setenv("BLOB_STORAGE_ACCOUNT_URL", "https://teststorage.blob.core.windows.net")
        monkeypatch.setenv("BLOB_CONTAINER_NAME", "reports")
        monkeypatch.setenv("BLOB_FOLDER_PATH", "dailysnapshots")

        config = load_config()

        assert config.is_local_env is False
        assert config.blob_storage_account_url == "https://teststorage.blob.core.windows.net"
        assert config.blob_container_name == "reports"
        assert config.blob_folder_path == "dailysnapshots"

