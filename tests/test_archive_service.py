"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: test_archive_service.py
Description: Test suite for the archive_service module; covers local file saving,
    blob upload, routing logic, and retry behavior.
"""

# import standard library
import csv
import dataclasses
import os
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

# import third-party libraries
import pytest

# import project modules
from archive_service import archive_runs


class TestLocalArchive:
    """Test local file system archiving."""

    def test_local_env_saves_csv(self, tmp_path, local_config, mock_credential):
        """Test that CSV is saved to local data/ directory in local environment."""
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            runs = [
                {
                    "pipeline_name": "Pipeline1", "status": "Succeeded",
                    "start_time": "2024-03-21 10:00:00", "end_time": "2024-03-21 10:15:00",
                    "duration_seconds": "15m", "run_id": "run1",
                },
                {
                    "pipeline_name": "Pipeline2", "status": "Failed",
                    "start_time": "2024-03-21 11:00:00", "end_time": "2024-03-21 11:30:00",
                    "duration_seconds": "30m", "run_id": "run2",
                },
            ]

            now_et = datetime(2024, 3, 21, 14, 30)
            archive_runs(runs, local_config, mock_credential, now_et)

            expected_file = Path("data") / "pipeline_runs_2024-03-21.csv"
            assert expected_file.exists(), f"File not created at {expected_file}"

            with open(expected_file, newline="") as f:
                saved_rows = list(csv.DictReader(f))
            assert len(saved_rows) == 2
            assert [r["pipeline_name"] for r in saved_rows] == ["Pipeline1", "Pipeline2"]
            assert [r["status"] for r in saved_rows] == ["Succeeded", "Failed"]

        finally:
            os.chdir(original_cwd)

    def test_local_creates_data_directory(self, tmp_path, local_config, mock_credential):
        """Test that data/ directory is created if it doesn't exist."""
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            runs = [{"pipeline_name": "Test", "status": "Succeeded"}]
            now_et = datetime(2024, 3, 21, 14, 30)

            assert not Path("data").exists()
            archive_runs(runs, local_config, mock_credential, now_et)

            assert Path("data").exists()
            assert Path("data").is_dir()

        finally:
            os.chdir(original_cwd)

    @patch("builtins.open", side_effect=OSError("disk full"))
    def test_local_save_raises_when_file_write_fails(
        self,
        mock_open,
        tmp_path,
        local_config,
        mock_credential,
        caplog,
    ):
        """Test that local archive logs and raises when writing CSV fails."""
        import logging

        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            runs = [{"pipeline_name": "Pipeline1", "status": "Succeeded"}]
            now_et = datetime(2024, 3, 21, 14, 30)

            with caplog.at_level(logging.ERROR, logger="archive_service"):
                with pytest.raises(OSError, match="disk full"):
                    archive_runs(runs, local_config, mock_credential, now_et)

            assert mock_open.called
            assert any("Failed to save archive to local file" in record.message for record in caplog.records)

        finally:
            os.chdir(original_cwd)


class TestBlobArchive:
    """Test Azure Blob Storage archiving."""

    @patch("archive_service.BlobClient")
    def test_production_env_uploads_csv_to_blob(self, mock_blob_client_class, base_config, mock_credential):
        """Test that CSV is uploaded to blob in production environment."""
        mock_blob_client = Mock()
        mock_blob_client_class.return_value = mock_blob_client
        mock_blob_client.exists.return_value = False

        runs = [{
            "pipeline_name": "Pipeline1", "status": "Succeeded",
            "start_time": "2024-03-21 10:00:00", "end_time": "2024-03-21 10:15:00",
            "duration_seconds": "15m", "run_id": "run1",
        }]

        now_et = datetime(2024, 3, 21, 14, 30)
        archive_runs(runs, base_config, mock_credential, now_et)

        mock_blob_client_class.assert_called_once_with(
            account_url="https://teststorage.blob.core.windows.net",
            container_name="reports",
            blob_name="dailysnapshots/pipeline_runs_2024-03-21.csv",
            credential=mock_credential,
        )
        mock_blob_client.upload_blob.assert_called_once()
        upload_call_args = mock_blob_client.upload_blob.call_args
        assert upload_call_args[1]["overwrite"] is True

    @patch("archive_service.BlobClient")
    def test_blob_overwrite_logs_warning(self, mock_blob_client_class, base_config, mock_credential, caplog):
        """Test that a warning is logged when overwriting an existing blob."""
        import logging
        mock_blob_client = Mock()
        mock_blob_client_class.return_value = mock_blob_client
        mock_blob_client.exists.return_value = True  # Blob already exists

        runs = [{"pipeline_name": "Test", "status": "Succeeded"}]
        now_et = datetime(2024, 3, 21, 14, 30)

        with caplog.at_level(logging.WARNING, logger="archive_service"):
            archive_runs(runs, base_config, mock_credential, now_et)

        assert any("Overwriting" in record.message for record in caplog.records)
        mock_blob_client.upload_blob.assert_called_once()

    def test_archive_raises_when_no_blob_url_in_production(self, base_config, mock_credential):
        """Production mode must fail fast when BLOB_STORAGE_ACCOUNT_URL is not set."""
        config = dataclasses.replace(base_config, blob_storage_account_url=None)
        runs = [{"pipeline_name": "Test", "status": "Succeeded"}]
        now_et = datetime(2024, 3, 21, 14, 30)

        with pytest.raises(ValueError, match="BLOB_STORAGE_ACCOUNT_URL is required in production mode"):
            archive_runs(runs, config, mock_credential, now_et)


class TestRetryLogic:
    """Test retry logic on blob upload failures."""

    @patch("archive_service.BlobClient")
    def test_retry_on_blob_failure(self, mock_blob_client_class, base_config, mock_credential):
        """Test that blob upload retries on transient failure."""
        mock_blob_client = Mock()
        mock_blob_client_class.return_value = mock_blob_client
        mock_blob_client.exists.return_value = False

        # raise exception first time, succeed second time
        mock_blob_client.upload_blob.side_effect = [
            Exception("Transient error"),
            None,
        ]

        runs = [{
            "pipeline_name": "Pipeline1", "status": "Succeeded",
            "start_time": "2024-03-21 10:00:00", "end_time": "2024-03-21 10:15:00",
            "duration_seconds": "15m", "run_id": "run1",
        }]

        now_et = datetime(2024, 3, 21, 14, 30)
        archive_runs(runs, base_config, mock_credential, now_et)

        assert mock_blob_client.upload_blob.call_count >= 1


class TestCSVContent:
    """Test CSV data content preservation."""

    def test_csv_content_matches_dataframe(self, tmp_path, local_config, mock_credential):
        """Test that CSV content matches input DataFrame."""
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            runs = [
                {
                    "pipeline_name": "ETL_A", "status": "Succeeded", "trigger_name": "Schedule",
                    "start_time": "2024-03-21 10:00:00", "end_time": "2024-03-21 10:30:00",
                    "duration_seconds": "30m", "run_id": "run1",
                },
                {
                    "pipeline_name": "ETL_B", "status": "Failed", "trigger_name": "Manual",
                    "start_time": "2024-03-21 11:00:00", "end_time": "2024-03-21 11:45:00",
                    "duration_seconds": "45m", "run_id": "run2",
                },
                {
                    "pipeline_name": "REPORT_X", "status": "InProgress", "trigger_name": "Schedule",
                    "start_time": "2024-03-21 12:00:00", "end_time": "N/A",
                    "duration_seconds": "15m", "run_id": "run3",
                },
            ]

            now_et = datetime(2024, 3, 21, 14, 30)
            archive_runs(runs, local_config, mock_credential, now_et)

            with open(Path("data") / "pipeline_runs_2024-03-21.csv", newline="") as f:
                saved_rows = list(csv.DictReader(f))

            assert len(saved_rows) == len(runs)
            assert list(saved_rows[0].keys()) == list(runs[0].keys())
            for saved, original in zip(saved_rows, runs):
                for key in original:
                    assert saved[key] == str(original[key])

        finally:
            os.chdir(original_cwd)

