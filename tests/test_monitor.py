"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: test_monitor.py
Description: Test suite for the monitor module; covers credential handling and
    pipeline run fetching from Synapse workspace.
"""

# import standard library
import dataclasses
from datetime import datetime, timezone
from unittest.mock import Mock, patch

# import project modules
from monitor import get_credential, get_recent_pipeline_runs


class TestGetCredential:
    """Test Azure credential creation."""

    @patch("monitor.DefaultAzureCredential")
    def test_get_credential_with_managed_identity_id(self, mock_cred_class, base_config):
        """Test credential creation with managed identity client ID."""
        mock_cred = Mock()
        mock_cred_class.return_value = mock_cred

        config = dataclasses.replace(base_config, managed_identity_client_id="test-client-id")
        credential = get_credential(config)

        mock_cred_class.assert_called_once_with(managed_identity_client_id="test-client-id")
        assert credential == mock_cred

    @patch("monitor.DefaultAzureCredential")
    def test_get_credential_without_managed_identity_id(self, mock_cred_class, base_config):
        """Test credential creation without managed identity client ID."""
        mock_cred = Mock()
        mock_cred_class.return_value = mock_cred

        credential = get_credential(base_config)

        mock_cred_class.assert_called_once_with()
        assert credential == mock_cred


class TestGetRecentPipelineRuns:
    """Test pipeline run fetching."""

    @patch("monitor.ArtifactsClient")
    def test_get_recent_pipeline_runs_single_page(self, mock_artifacts_client_class, base_config, mock_credential):
        """Test fetching pipeline runs with single page of results."""
        mock_client = Mock()
        mock_artifacts_client_class.return_value = mock_client

        mock_run = Mock()
        mock_run.pipeline_name = "TestPipeline"
        mock_run.status = "Succeeded"
        mock_run.run_id = "run123"
        mock_run.invoked_by = Mock(name="Schedule", invoked_by_type="Schedule")
        mock_run.run_start = datetime(2026, 3, 21, 10, 0, 0, tzinfo=timezone.utc)
        mock_run.run_end = datetime(2026, 3, 21, 10, 15, 0, tzinfo=timezone.utc)

        mock_result = Mock()
        mock_result.value = [mock_run]
        mock_result.continuation_token = None

        mock_client.pipeline_run.query_pipeline_runs_by_workspace.return_value = mock_result

        runs = get_recent_pipeline_runs(mock_credential, base_config)

        assert len(runs) == 1
        assert runs[0]["pipeline_name"] == "TestPipeline"
        assert runs[0]["status"] == "Succeeded"
        assert runs[0]["run_id"] == "run123"

    @patch("monitor.ArtifactsClient")
    def test_get_recent_pipeline_runs_multiple_pages(self, mock_artifacts_client_class, base_config, mock_credential):
        """Test fetching pipeline runs with pagination."""
        mock_client = Mock()
        mock_artifacts_client_class.return_value = mock_client

        mock_run1 = Mock()
        mock_run1.pipeline_name = "Pipeline1"
        mock_run1.status = "Succeeded"
        mock_run1.run_id = "run1"
        mock_run1.invoked_by = None
        mock_run1.run_start = datetime(2026, 3, 21, 10, 0, 0, tzinfo=timezone.utc)
        mock_run1.run_end = datetime(2026, 3, 21, 10, 15, 0, tzinfo=timezone.utc)

        mock_run2 = Mock()
        mock_run2.pipeline_name = "Pipeline2"
        mock_run2.status = "Failed"
        mock_run2.run_id = "run2"
        mock_run2.invoked_by = None
        mock_run2.run_start = datetime(2026, 3, 21, 11, 0, 0, tzinfo=timezone.utc)
        mock_run2.run_end = datetime(2026, 3, 21, 11, 30, 0, tzinfo=timezone.utc)

        mock_result1 = Mock()
        mock_result1.value = [mock_run1]
        mock_result1.continuation_token = "token123"

        mock_result2 = Mock()
        mock_result2.value = [mock_run2]
        mock_result2.continuation_token = None

        mock_client.pipeline_run.query_pipeline_runs_by_workspace.side_effect = [mock_result1, mock_result2]

        runs = get_recent_pipeline_runs(mock_credential, base_config)

        assert len(runs) == 2
        assert runs[0]["pipeline_name"] == "Pipeline1"
        assert runs[1]["pipeline_name"] == "Pipeline2"

    @patch("monitor.ArtifactsClient")
    def test_pipeline_run_duration_calculation(self, mock_artifacts_client_class, base_config, mock_credential):
        """Test that pipeline run duration is correctly calculated."""
        mock_client = Mock()
        mock_artifacts_client_class.return_value = mock_client

        mock_run = Mock()
        mock_run.pipeline_name = "TestPipeline"
        mock_run.status = "Succeeded"
        mock_run.run_id = "run123"
        mock_run.invoked_by = None
        # 1 hour, 30 minutes duration
        mock_run.run_start = datetime(2026, 3, 21, 10, 0, 0, tzinfo=timezone.utc)
        mock_run.run_end = datetime(2026, 3, 21, 11, 30, 0, tzinfo=timezone.utc)

        mock_result = Mock()
        mock_result.value = [mock_run]
        mock_result.continuation_token = None

        mock_client.pipeline_run.query_pipeline_runs_by_workspace.return_value = mock_result

        runs = get_recent_pipeline_runs(mock_credential, base_config)

        assert len(runs) == 1
        assert runs[0]["duration_seconds"] == "1h 30m 0s"

    @patch("monitor.ArtifactsClient")
    def test_pipeline_run_without_end_time(self, mock_artifacts_client_class, base_config, mock_credential):
        """Test pipeline run that hasn't ended yet."""
        mock_client = Mock()
        mock_artifacts_client_class.return_value = mock_client

        mock_run = Mock()
        mock_run.pipeline_name = "TestPipeline"
        mock_run.status = "InProgress"
        mock_run.run_id = "run123"
        mock_run.invoked_by = None
        mock_run.run_start = datetime(2026, 3, 21, 10, 0, 0, tzinfo=timezone.utc)
        mock_run.run_end = None

        mock_result = Mock()
        mock_result.value = [mock_run]
        mock_result.continuation_token = None

        mock_client.pipeline_run.query_pipeline_runs_by_workspace.return_value = mock_result

        runs = get_recent_pipeline_runs(mock_credential, base_config)

        assert len(runs) == 1
        assert runs[0]["status"] == "InProgress"
        assert runs[0]["end_time"] == "N/A"
        # Duration should be calculated from start to now
        assert runs[0]["duration_seconds"] is not None

    @patch("monitor.ArtifactsClient")
    def test_pipeline_run_time_formatting(self, mock_artifacts_client_class, base_config, mock_credential):
        """Test that pipeline run times are formatted correctly in UTC."""
        mock_client = Mock()
        mock_artifacts_client_class.return_value = mock_client

        mock_run = Mock()
        mock_run.pipeline_name = "TestPipeline"
        mock_run.status = "Succeeded"
        mock_run.run_id = "run123"
        mock_run.invoked_by = None
        # UTC time
        mock_run.run_start = datetime(2026, 3, 21, 15, 0, 0, tzinfo=timezone.utc)
        mock_run.run_end = datetime(2026, 3, 21, 15, 15, 0, tzinfo=timezone.utc)

        mock_result = Mock()
        mock_result.value = [mock_run]
        mock_result.continuation_token = None

        mock_client.pipeline_run.query_pipeline_runs_by_workspace.return_value = mock_result

        runs = get_recent_pipeline_runs(mock_credential, base_config)

        assert len(runs) == 1
        # UTC 15:00:00 is displayed as-is
        assert runs[0]["start_time"] == "2026-03-21 15:00:00"
        assert runs[0]["end_time"] == "2026-03-21 15:15:00"

