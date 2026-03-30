"""
Copyright (c) AtLongLast Analytics LLC

Licensed under the Apache License, Version 2.0

Project: https://github.com/AtLongLastAnalytics/vigil
Author: Robert Long
Date: 2026-03
Version: 0.1.0

File: email_service.py
Description: Generates HTML email body from pipeline run data and sends it via
    Azure Communication Services.
"""

# import standard library
import html
import logging
from datetime import datetime

# import third-party libraries
from azure.communication.email import EmailClient
from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

# import project modules
from constants import PipelineStatus

# initialize logger
logger = logging.getLogger(__name__)


def _cell(value) -> str:
    """Return html-escaped string, or 'N/A' if value is None."""
    return html.escape(str(value)) if value is not None else "N/A"


def generate_email_body(runs: list[dict], now_utc: datetime) -> str:
    """
    Generate HTML email body with pipeline status summary.

    Args:
        runs (list[dict]): list of pipeline run dictionaries
        now_utc (datetime): current datetime in the configured timezone

    Returns:
        str: HTML string for email body
    """
    total_runs = len(runs)
    succeeded = sum(1 for r in runs if r['status'] == PipelineStatus.SUCCEEDED)
    failed = sum(1 for r in runs if r['status'] == PipelineStatus.FAILED)
    in_progress = sum(1 for r in runs if r['status'] == PipelineStatus.IN_PROGRESS)
    success_rate = (succeeded / total_runs * 100) if total_runs > 0 else 0

    # failed pipelines
    failed_runs = sorted(
        [r for r in runs if r['status'] == PipelineStatus.FAILED],
        key=lambda r: r['start_time'],
        reverse=True,
    )
    if failed_runs:
        failed_rows = "".join(
            f"""
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;">{html.escape(str(row['pipeline_name']))}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{html.escape(str(row['trigger_name']))}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{html.escape(str(row['start_time']))}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{html.escape(str(row['end_time']))}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{_cell(row['duration_seconds'])}</td>
            </tr>
            """
            for row in failed_runs
        )
    else:
        failed_rows = """
            <tr>
                <td colspan="5" style="padding: 12px; text-align: center; color: #10b981; font-weight: bold;">
                    No failed pipelines!
                </td>
            </tr>
        """

    # in-progress pipelines
    in_progress_runs = sorted(
        [r for r in runs if r['status'] == PipelineStatus.IN_PROGRESS],
        key=lambda r: r['start_time'],
        reverse=True,
    )
    if in_progress_runs:
        in_progress_rows = "".join(
            f"""
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;">{html.escape(str(row['pipeline_name']))}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{html.escape(str(row['trigger_name']))}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{_cell(row['start_time'])}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{_cell(row['end_time'])}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{_cell(row['duration_seconds'])}</td>
            </tr>
            """
            for row in in_progress_runs
        )
    else:
        in_progress_rows = """
            <tr>
                <td colspan="5" style="padding: 12px; text-align: center; color: #6b7280;">
                    No pipelines currently running
                </td>
            </tr>
        """

    _st_body = (
        "font-family: Arial, sans-serif; line-height: 1.6; color: #333; "
        "max-width: 800px; margin: 0 auto; padding: 20px;"
    )
    _st_header = (
        "background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); "
        "color: #000000; padding: 30px; border-radius: 8px; margin-bottom: 20px;"
    )
    _st_stat = "padding: 10px; text-align: right; font-size: 20px; font-weight: bold;"
    _st_card = (
        "background: white; border: 1px solid #e5e7eb; "
        "border-radius: 8px; padding: 20px; margin-bottom: 20px;"
    )
    _st_footer = (
        "background: #f9fafb; padding: 15px; border-radius: 8px; "
        "text-align: center; color: #6b7280; font-size: 12px;"
    )
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset="UTF-8"></head>
    <body style="{_st_body}">
        <div style="{_st_header}">
            <h1 style="margin: 0 0 10px 0;">Vigil — Daily Pipeline Report</h1>
            <p style="margin: 0; opacity: 0.9;">{now_utc.strftime('%A, %B %d, %Y')}</p>
        </div>

        <div style="background: #f9fafb; padding: 20px; border-radius: 8px; margin-bottom: 20px;">
            <h2 style="margin: 0 0 15px 0; color: #1f2937;">📊 Summary Statistics</h2>
            <table style="width: 100%; border-collapse: collapse;">
                <tr>
                    <td style="padding: 10px; font-weight: bold; width: 50%;">Total Pipeline Runs:</td>
                    <td style="padding: 10px; text-align: right; font-size: 20px; font-weight: bold;">{total_runs}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Succeeded:</td>
                    <td style="{_st_stat} color: #10b981;">{succeeded}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">Failed:</td>
                    <td style="{_st_stat} color: #ef4444;">{failed}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; font-weight: bold;">In Progress:</td>
                    <td style="{_st_stat} color: #3b82f6;">{in_progress}</td>
                </tr>
                <tr style="border-top: 2px solid #e5e7eb;">
                    <td style="padding: 10px; font-weight: bold;">Success Rate:</td>
                    <td style="{_st_stat} color: #10b981;">{success_rate:.1f}%</td>
                </tr>
            </table>
        </div>

        <div style="{_st_card}">
            <h2 style="margin: 0 0 15px 0; color: #ef4444;">Failed Pipelines</h2>
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background: #f3f4f6;">
                        <th style="padding: 10px; border: 1px solid #ddd;">Pipeline Name</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">Trigger</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">Start Time</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">End Time</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">Duration</th>
                    </tr>
                </thead>
                <tbody>{failed_rows}</tbody>
            </table>
        </div>

        <div style="{_st_card}">
            <h2 style="margin: 0 0 15px 0; color: #3b82f6;">In Progress Pipelines</h2>
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background: #f3f4f6;">
                        <th style="padding: 10px; border: 1px solid #ddd;">Pipeline Name</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">Trigger</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">Start Time</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">End Time</th>
                        <th style="padding: 10px; border: 1px solid #ddd;">Duration</th>
                    </tr>
                </thead>
                <tbody>{in_progress_rows}</tbody>
            </table>
        </div>

        <div style="{_st_footer}">
            <p style="margin: 0;">This is an automated report.</p>
            <p style="margin: 5px 0 0 0;">Report generated on {now_utc.strftime('%B %d, %Y %I:%M %p %Z')}</p>
        </div>
    </body>
    </html>
    """

    return html_body


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def _send_with_retry(email_client: EmailClient, message: dict) -> dict:
    """
    Send email via ACS with retry logic.

    Retries up to 3 times with exponential backoff on transient failures.

    Args:
        email_client (EmailClient): Azure Communication Services email client
        message (dict): message dictionary with content, recipients, and sender

    Returns:
        dict: result dictionary with status and optional error

    Raises:
        Exception: if all retry attempts fail
    """
    poller = email_client.begin_send(message)
    return poller.result()


def send_email(subject: str, html_body: str, acs_endpoint: str,
               credential, config_sender_address: str, recipient_list: list[str]) -> None:
    """
    Send email via Azure Communication Services using managed identity.

    Args:
        subject (str): email subject line
        html_body (str): HTML email body
        acs_endpoint (str): Azure Communication Services endpoint URL
        credential: Azure TokenCredential (e.g. DefaultAzureCredential)
        config_sender_address (str): sender email address
        recipient_list (list[str]): list of recipient email addresses

    Raises:
        Exception: if email send fails
    """
    try:
        email_client = EmailClient(endpoint=acs_endpoint, credential=credential)

        message = {
            "content": {"subject": subject, "html": html_body},
            "recipients": {
                "to": [{"address": addr} for addr in recipient_list]
            },
            "senderAddress": config_sender_address
        }

        logger.info(
            f"Sending email to {len(recipient_list)} recipient(s)",
            extra={"custom_dimensions": {"recipient_count": len(recipient_list)}},
        )

        # send with retry logic
        result = _send_with_retry(email_client, message)

        if result["status"] != "Succeeded":
            error_msg = result.get("error", "Unknown error")
            logger.error(
                f"Email send failed with status {result['status']}: {error_msg}"
            )
            raise RuntimeError(f"Failed to send email: {error_msg}")

        logger.info("Email sent successfully")

    except Exception as e:
        logger.error(f"Exception while sending email: {e}", exc_info=True)
        raise

