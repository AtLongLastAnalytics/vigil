"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: test_email_service.py
Description: Test suite for the email_service module; covers HTML generation and
    email sending via Azure Communication Services.
"""

# import standard library
from datetime import datetime
from unittest.mock import Mock, patch

# import third-party libraries
import pytest

# import project modules
from email_service import _send_with_retry, generate_email_body, send_email


class TestGenerateEmailBody:
    """Test email body generation."""

    def test_generate_email_with_failed_pipelines(self):
        """Test email generation with failed pipelines."""
        runs = [
            {
                "pipeline_name": "Pipeline1",
                "status": "Failed",
                "trigger_name": "Manual",
                "trigger_type": "Manual",
                "start_time": "2026-03-21 10:00:00",
                "end_time": "2026-03-21 10:30:00",
                "duration_seconds": "0h 30m 0s",
                "run_id": "run1"
            },
            {
                "pipeline_name": "Pipeline2",
                "status": "Succeeded",
                "trigger_name": "Schedule",
                "trigger_type": "Schedule",
                "start_time": "2026-03-21 09:00:00",
                "end_time": "2026-03-21 09:15:00",
                "duration_seconds": "0h 15m 0s",
                "run_id": "run2"
            }
        ]

        now_et = datetime.now()
        html_body = generate_email_body(runs, now_et)

        assert "Pipeline1" in html_body
        assert "Succeeded" in html_body or "success_rate" in html_body.lower()
        assert "Failed" in html_body

    def test_generate_email_with_no_failed_pipelines(self):
        """Test email generation when there are no failed pipelines."""
        runs = [
            {
                "pipeline_name": "Pipeline1",
                "status": "Succeeded",
                "trigger_name": "Schedule",
                "trigger_type": "Schedule",
                "start_time": "2026-03-21 10:00:00",
                "end_time": "2026-03-21 10:15:00",
                "duration_seconds": "0h 15m 0s",
                "run_id": "run1"
            }
        ]

        now_et = datetime.now()
        html_body = generate_email_body(runs, now_et)

        assert "No failed pipelines!" in html_body

    def test_generate_email_with_in_progress_pipelines(self):
        """Test email generation with in-progress pipelines."""
        runs = [
            {
                "pipeline_name": "Pipeline1",
                "status": "InProgress",
                "trigger_name": "Manual",
                "trigger_type": "Manual",
                "start_time": "2026-03-21 10:00:00",
                "end_time": "N/A",
                "duration_seconds": "0h 30m 0s",
                "run_id": "run1"
            }
        ]

        now_et = datetime.now()
        html_body = generate_email_body(runs, now_et)

        assert "Pipeline1" in html_body
        assert "InProgress" in html_body or "In Progress" in html_body

    def test_generate_email_with_empty_runs(self):
        """Test email generation with empty runs list."""
        runs = []

        now_et = datetime.now()
        html_body = generate_email_body(runs, now_et)

        assert html_body is not None
        assert len(html_body) > 0
        assert "No failed pipelines!" in html_body

    def test_pipeline_names_are_html_escaped(self):
        """Test that pipeline names with HTML special characters are escaped in the email body."""
        runs = [
            {
                "pipeline_name": "<script>alert('xss')</script>",
                "status": "Failed",
                "trigger_name": "Schedule & Manual",
                "trigger_type": "Schedule",
                "start_time": "2026-03-21 10:00:00",
                "end_time": "2026-03-21 10:30:00",
                "duration_seconds": "0h 30m 0s",
                "run_id": "run1"
            }
        ]

        now_et = datetime.now()
        html_body = generate_email_body(runs, now_et)

        # Raw script tag must not appear in the output
        assert "<script>" not in html_body
        # Escaped versions must be present
        assert "&lt;script&gt;" in html_body
        # Ampersand in trigger_name must be escaped
        assert "Schedule &amp; Manual" in html_body

    def test_email_contains_html_structure(self):
        """Test that email body contains valid HTML structure."""
        runs = [
            {
                "pipeline_name": "Pipeline1",
                "status": "Succeeded",
                "trigger_name": "Schedule",
                "trigger_type": "Schedule",
                "start_time": "2026-03-21 10:00:00",
                "end_time": "2026-03-21 10:15:00",
                "duration_seconds": "0h 15m 0s",
                "run_id": "run1"
            }
        ]

        now_et = datetime.now()
        html_body = generate_email_body(runs, now_et)

        assert "<!DOCTYPE html>" in html_body
        assert "<html>" in html_body
        assert "</html>" in html_body
        assert "charset" in html_body


class TestSendEmail:
    """Test email sending."""

    @patch("email_service.EmailClient")
    def test_send_email_success(self, mock_email_client_class):
        """Test successful email sending."""
        # setup mock
        mock_client = Mock()
        mock_email_client_class.return_value = mock_client

        mock_poller = Mock()
        mock_poller.result.return_value = {"status": "Succeeded"}
        mock_client.begin_send.return_value = mock_poller

        mock_credential = Mock()

        # call function
        send_email(
            subject="Test Subject",
            html_body="<html>Test</html>",
            acs_endpoint="https://test.communication.azure.com",
            credential=mock_credential,
            config_sender_address="noreply@test.com",
            recipient_list=["user@example.com"]
        )

        # assertions
        mock_email_client_class.assert_called_once_with(
            endpoint="https://test.communication.azure.com", credential=mock_credential
        )
        mock_client.begin_send.assert_called_once()

    @patch("email_service.EmailClient")
    def test_send_email_failure(self, mock_email_client_class):
        """Test email sending failure."""
        # setup mock
        mock_client = Mock()
        mock_email_client_class.return_value = mock_client

        mock_poller = Mock()
        mock_poller.result.return_value = {"status": "Failed", "error": "Test error"}
        mock_client.begin_send.return_value = mock_poller

        mock_credential = Mock()

        # call function and expect exception
        with pytest.raises(Exception, match="Failed to send email"):
            send_email(
                subject="Test Subject",
                html_body="<html>Test</html>",
                acs_endpoint="https://test.communication.azure.com",
                credential=mock_credential,
                config_sender_address="noreply@test.com",
                recipient_list=["user@example.com"]
            )

    @patch("email_service.EmailClient")
    def test_send_email_to_multiple_recipients(self, mock_email_client_class):
        """Test sending email to multiple recipients."""
        # setup mock
        mock_client = Mock()
        mock_email_client_class.return_value = mock_client

        mock_poller = Mock()
        mock_poller.result.return_value = {"status": "Succeeded"}
        mock_client.begin_send.return_value = mock_poller

        mock_credential = Mock()

        # call function
        recipients = ["user1@example.com", "user2@example.com", "user3@example.com"]
        send_email(
            subject="Test Subject",
            html_body="<html>Test</html>",
            acs_endpoint="https://test.communication.azure.com",
            credential=mock_credential,
            config_sender_address="noreply@test.com",
            recipient_list=recipients
        )

        # verify call
        call_args = mock_client.begin_send.call_args
        assert call_args is not None
        message = call_args[0][0]
        assert len(message["recipients"]["to"]) == 3


class TestSendWithRetry:
    """Test _send_with_retry retry behaviour."""

    @patch("time.sleep")
    def test_retries_on_transient_error_then_succeeds(self, mock_sleep):
        """First begin_send raises, second attempt succeeds — verify retry and success."""
        mock_client = Mock()

        mock_success_poller = Mock()
        mock_success_poller.result.return_value = {"status": "Succeeded"}

        mock_client.begin_send.side_effect = [
            Exception("Transient network error"),
            mock_success_poller,
        ]

        message = {
            "content": {"subject": "Test", "html": "<html></html>"},
            "recipients": {"to": [{"address": "user@example.com"}]},
            "senderAddress": "noreply@test.com",
        }

        result = _send_with_retry(mock_client, message)

        assert result["status"] == "Succeeded"
        assert mock_client.begin_send.call_count == 2

    @patch("time.sleep")
    def test_exhausted_retries_raises_exception(self, mock_sleep):
        """All 3 attempts fail — verify the exception is re-raised."""
        mock_client = Mock()
        mock_client.begin_send.side_effect = Exception("Persistent error")

        message = {
            "content": {"subject": "Test", "html": "<html></html>"},
            "recipients": {"to": [{"address": "user@example.com"}]},
            "senderAddress": "noreply@test.com",
        }

        with pytest.raises(Exception, match="Persistent error"):
            _send_with_retry(mock_client, message)

        assert mock_client.begin_send.call_count == 3

    @patch("email_service.EmailClient")
    def test_non_succeeded_status_raises_runtime_error(self, mock_email_client_class):
        """result['status'] != 'Succeeded' — verify RuntimeError is raised."""
        mock_client = Mock()
        mock_email_client_class.return_value = mock_client

        mock_poller = Mock()
        mock_poller.result.return_value = {"status": "Running", "error": "Still processing"}
        mock_client.begin_send.return_value = mock_poller

        with pytest.raises(RuntimeError, match="Failed to send email"):
            send_email(
                subject="Test Subject",
                html_body="<html>Test</html>",
                acs_endpoint="https://test.communication.azure.com",
                credential=Mock(),
                config_sender_address="noreply@test.com",
                recipient_list=["user@example.com"],
            )

