"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: test_function_app.py
Description: Test suite for the function_app orchestration flow.
"""

# import standard library
from unittest.mock import Mock, patch

# import third-party libraries
import pytest

# import project modules
from function_app import vigil_monitor


class TestVigilMonitor:
    """Test orchestration behaviour of the timer-triggered function."""

    @patch("function_app.archive_runs")
    @patch("function_app.send_email")
    @patch("function_app.generate_email_body")
    @patch("function_app.get_recent_pipeline_runs")
    @patch("function_app.get_credential")
    @patch("function_app.load_config")
    def test_success_flow_sends_and_archives(
        self,
        mock_load_config,
        mock_get_credential,
        mock_get_recent_pipeline_runs,
        mock_generate_email_body,
        mock_send_email,
        mock_archive_runs,
    ):
        """Successful run should fetch, format, send email, and archive results."""
        config = Mock()
        config.hours_back = 24

        config.acs_endpoint = "https://example.communication.azure.com"
        config.sender_address = "noreply@example.com"
        config.recipient_list = ["user@example.com"]

        credential = Mock()
        runs = [
            {
                "pipeline_name": "PipelineA",
                "status": "Failed",
                "trigger_name": "Manual",
                "trigger_type": "Manual",
                "start_time": "2026-03-28 08:00:00",
                "end_time": "2026-03-28 08:15:00",
                "duration_seconds": "0h 15m 0s",
                "run_id": "run-123",
            }
        ]

        mock_load_config.return_value = config
        mock_get_credential.return_value = credential
        mock_get_recent_pipeline_runs.return_value = runs
        mock_generate_email_body.return_value = "<html>report</html>"

        vigil_monitor(Mock())

        mock_load_config.assert_called_once_with()
        mock_get_credential.assert_called_once_with(config)
        mock_get_recent_pipeline_runs.assert_called_once_with(credential, config)
        mock_generate_email_body.assert_called_once()
        mock_send_email.assert_called_once()
        mock_archive_runs.assert_called_once()

        send_args = mock_send_email.call_args.args
        assert send_args[0].startswith("Vigil - Pipeline Alert: 1 Failed")
        assert send_args[1] == "<html>report</html>"
        assert send_args[2] == config.acs_endpoint
        assert send_args[3] == credential
        assert send_args[4] == config.sender_address
        assert send_args[5] == config.recipient_list

    @patch("function_app.archive_runs")
    @patch("function_app.send_email")
    @patch("function_app.get_recent_pipeline_runs")
    @patch("function_app.get_credential")
    @patch("function_app.load_config")
    def test_no_runs_exits_without_email_or_archive(
        self,
        mock_load_config,
        mock_get_credential,
        mock_get_recent_pipeline_runs,
        mock_send_email,
        mock_archive_runs,
    ):
        """No pipeline runs should short-circuit before email and archive steps."""
        config = Mock()
        config.hours_back = 24


        mock_load_config.return_value = config
        mock_get_credential.return_value = Mock()
        mock_get_recent_pipeline_runs.return_value = []

        vigil_monitor(Mock())

        mock_send_email.assert_not_called()
        mock_archive_runs.assert_not_called()

    @patch("function_app.load_config", side_effect=ValueError("bad config"))
    def test_config_error_is_raised(self, _mock_load_config):
        """Configuration errors should be raised to fail the function execution."""
        with pytest.raises(ValueError, match="bad config"):
            vigil_monitor(Mock())

    @patch("function_app.get_recent_pipeline_runs", side_effect=RuntimeError("synapse down"))
    @patch("function_app.get_credential")
    @patch("function_app.load_config")
    def test_unexpected_error_is_raised(
        self,
        mock_load_config,
        _mock_get_credential,
        _mock_get_recent_pipeline_runs,
    ):
        """Unexpected errors should be re-raised for host-level retries/alerts."""
        config = Mock()
        config.hours_back = 24

        mock_load_config.return_value = config

        with pytest.raises(RuntimeError, match="synapse down"):
            vigil_monitor(Mock())
